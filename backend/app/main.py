"""FastAPI AI Librarian Service for Diabetes Literature Archive."""

from __future__ import annotations

import ipaddress
import logging
import time
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from starlette.datastructures import Headers, MutableHeaders
from starlette.middleware.body_limit import RequestBodyLimitMiddleware
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.app.config import settings
from backend.app.librarian import (
    DKA_HHS_SLUG,
    get_catalog_content,
    parse_catalog_slugs,
    query_librarian,
    resolve_slug_to_file,
)
from backend.app.safety import EDUCATIONAL_EMERGENCY_NOTICE, evaluate_safety

logger = logging.getLogger(__name__)


def normalize_client_ip(raw_ip: str | None) -> str:
    """Normalize IPv6 addresses to /64 prefix to prevent per-address rate-limit rotation."""
    cleaned = (raw_ip or "").strip().split("%")[0]
    if not cleaned:
        return "127.0.0.1"
    try:
        addr = ipaddress.ip_address(cleaned)
        if isinstance(addr, ipaddress.IPv6Address):
            return str(ipaddress.ip_network(f"{addr}/64", strict=False))
        return str(addr)
    except ValueError:
        return cleaned


class SecurityHeadersMiddleware:
    """Pure ASGI middleware attaching security headers to all HTTP responses."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
                headers["Cross-Origin-Resource-Policy"] = "same-origin"
                headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
                headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                if path.startswith("/api/"):
                    headers["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, send_with_headers)


class RateLimitMiddleware:
    """Bounded pure ASGI per-IP rate limiting middleware for POST /api/ask."""

    def __init__(
        self,
        app: ASGIApp,
        max_requests_per_minute: int = 10,
        max_tracked_ips: int = 10000,
    ) -> None:
        self.app = app
        self.max_requests = max_requests_per_minute
        self.max_tracked_ips = max_tracked_ips
        self.request_records: OrderedDict[str, list[float]] = OrderedDict()

    def _extract_client_ip(self, scope: Scope) -> str:
        client = scope.get("client")
        peer_ip = client[0] if client else "127.0.0.1"
        if peer_ip in settings.TRUSTED_PROXY_IPS:
            headers = Headers(scope=scope)
            cf_ip = headers.get("cf-connecting-ip")
            if cf_ip:
                return normalize_client_ip(cf_ip)
            xff = headers.get("x-forwarded-for")
            if xff:
                return normalize_client_ip(xff.split(",")[0])
        return normalize_client_ip(peer_ip)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope.get("method", "").upper() == "POST"
            and scope.get("path", "").startswith("/api/ask")
        ):
            client_ip = self._extract_client_ip(scope)
            now = time.time()
            cutoff = now - 60.0

            existing = self.request_records.get(client_ip, [])
            timestamps = [t for t in existing if t > cutoff]
            if len(timestamps) >= self.max_requests:
                self.request_records[client_ip] = timestamps
                self.request_records.move_to_end(client_ip)
                response = Response(
                    content='{"detail": "Rate limit exceeded. Please wait a minute before querying again."}',
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    media_type="application/json",
                    headers={"Retry-After": "60"},
                )
                await response(scope, receive, send)
                return

            timestamps.append(now)
            self.request_records[client_ip] = timestamps
            self.request_records.move_to_end(client_ip)
            while len(self.request_records) > self.max_tracked_ips:
                self.request_records.popitem(last=False)

        await self.app(scope, receive, send)


app = FastAPI(
    title="Diabetes Literature AI Librarian API",
    description="Read-only Karpathy llm-wiki AI Librarian for diabetes research",
    version="0.1.0",
    docs_url="/docs" if settings.ENABLE_API_DOCS else None,
    redoc_url="/redoc" if settings.ENABLE_API_DOCS else None,
    openapi_url="/openapi.json" if settings.ENABLE_API_DOCS else None,
)

# Starlette evaluates middlewares in LIFO order:
# Outermost -> SecurityHeaders -> TrustedHost -> CORS -> RequestBodyLimit -> RateLimit -> Router
app.add_middleware(
    RateLimitMiddleware,
    max_requests_per_minute=settings.RATE_LIMIT_PER_MINUTE,
    max_tracked_ips=settings.MAX_RATE_LIMIT_IPS,
)
app.add_middleware(
    RequestBodyLimitMiddleware,
    max_body_size=settings.MAX_REQUEST_BODY_BYTES,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)
app.add_middleware(SecurityHeadersMiddleware)


# Bounded In-Memory TTL/LRU Cache for identical queries
class QueryCache:
    def __init__(self, ttl_seconds: int = 3600, max_entries: int = 512):
        self.ttl = ttl_seconds
        self.max_entries = max_entries
        self.cache: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()

    def get(self, key: str) -> dict[str, Any] | None:
        if key in self.cache:
            timestamp, data = self.cache[key]
            if time.time() - timestamp < self.ttl:
                self.cache.move_to_end(key)
                return {**data}
            del self.cache[key]
        return None

    def set(self, key: str, data: dict[str, Any]) -> None:
        self.cache[key] = (time.time(), {**data})
        self.cache.move_to_end(key)
        while len(self.cache) > self.max_entries:
            self.cache.popitem(last=False)


query_cache = QueryCache(
    ttl_seconds=settings.CACHE_TTL_SECONDS,
    max_entries=settings.MAX_CACHE_ENTRIES,
)


async def verify_turnstile_token(token: str | None) -> bool:
    """Verify Cloudflare Turnstile token when TURNSTILE_SECRET is configured."""
    secret = settings.TURNSTILE_SECRET.get_secret_value().strip()
    if not secret:
        return True
    if not token or len(token) > 2048 or not settings.TURNSTILE_HOSTNAMES:
        return False

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": secret, "response": token},
            )
            if resp.status_code != 200:
                return False
            result = resp.json()
            return (
                result.get("success") is True
                and result.get("action") == "ask"
                and result.get("hostname") in set(settings.TURNSTILE_HOSTNAMES)
            )
    except (httpx.HTTPError, ValueError):
        return False


# Request and Response Models
class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000, description="User question about diabetes research")
    cf_turnstile_response: str | None = Field(default=None, max_length=2048)
    mode: Literal["simple", "research"] = "simple"
    article_slug: str | None = Field(default=None, max_length=120)


class InternalWikiPage(BaseModel):
    slug: str
    title: str


class AskResponse(BaseModel):
    answer_markdown: str
    internal_wiki_links: list[str] = Field(default_factory=list)
    internal_wiki_pages: list[InternalWikiPage] = Field(default_factory=list)
    external_sources: list[dict[str, Any]] = Field(default_factory=list)
    disclaimer: str
    is_blocked: bool = False
    cached: bool = False
    mode: str = "simple"
    safety_notice: str | None = None
    synthesis_offline: bool = False


class HealthResponse(BaseModel):
    status: str
    catalog_readable: bool
    docs_dir_exists: bool
    articles_count: int


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    """Verify catalog and docs directory availability without leaking host filesystem paths."""
    docs_dir = Path(settings.DOCS_DIR)
    readable = False
    articles_count = 0
    try:
        content = get_catalog_content()
        readable = len(content) > 0
        if readable:
            articles_count = len(parse_catalog_slugs(content))
    except (OSError, ValueError):
        readable = False

    return HealthResponse(
        status="healthy" if readable else "degraded",
        catalog_readable=readable,
        docs_dir_exists=docs_dir.exists(),
        articles_count=articles_count,
    )


@app.post("/api/ask", response_model=AskResponse)
async def ask_archive(request: AskRequest):
    """Process user query with pre-LLM safety guardrails and two-step literature lookup."""
    query_text = request.query.strip()

    scoped_slug: str | None = None
    if request.article_slug is not None and request.article_slug.strip() != "":
        candidate = request.article_slug.strip().lower()
        if not candidate.startswith("/"):
            candidate = f"/{candidate}"
        if not candidate.endswith("/"):
            candidate = f"{candidate}/"
        allowed_slugs = set(parse_catalog_slugs(get_catalog_content()))
        if not resolve_slug_to_file(candidate, allowed_slugs=allowed_slugs):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or unknown article_slug",
            )
        scoped_slug = candidate

    # 1. Evaluate Pre-LLM Safety (before Turnstile so emergency alerts are never delayed)
    safety = evaluate_safety(query_text)
    if safety.is_blocked:
        return AskResponse(
            answer_markdown=safety.response_message or "Query blocked for clinical safety.",
            internal_wiki_links=[],
            internal_wiki_pages=[],
            external_sources=[],
            disclaimer="Automated safety block: Emergency triage or prescriptive advice requested.",
            is_blocked=True,
            cached=False,
            mode=request.mode,
            safety_notice=None,
            synthesis_offline=False,
        )

    effective_notice = safety.safety_notice or (
        EDUCATIONAL_EMERGENCY_NOTICE if scoped_slug == DKA_HHS_SLUG else None
    )

    # 2. Optional Turnstile verification when configured
    if not await verify_turnstile_token(request.cf_turnstile_response):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bot verification failed.",
        )

    # 3. Check normalized in-memory TTL cache (without mutating stored dict)
    normalized_cache_key = f"v5|{request.mode}|{scoped_slug or '*'}|{safety.sanitized_query.lower()}"
    cached_result = query_cache.get(normalized_cache_key)
    if cached_result:
        return AskResponse(**{**cached_result, "cached": True})

    # 4. Two-Step Catalog Routing (hybrid anchor + related when scoped) & Grounded Synthesis
    try:
        librarian_response = await query_librarian(
            safety.sanitized_query,
            mode=request.mode,
            article_slug=scoped_slug,
            safety_notice=effective_notice,
        )
    except Exception as exc:
        request_id = str(uuid.uuid4())
        logger.exception("Librarian engine error (ref=%s): %s", request_id, type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal librarian service error (ref: {request_id}).",
        ) from exc

    response_data = {
        "answer_markdown": librarian_response.answer_markdown,
        "internal_wiki_links": librarian_response.internal_wiki_links,
        "internal_wiki_pages": librarian_response.internal_wiki_pages,
        "external_sources": librarian_response.external_sources,
        "disclaimer": librarian_response.disclaimer,
        "is_blocked": False,
        "cached": False,
        "mode": librarian_response.mode,
        "safety_notice": librarian_response.safety_notice,
        "synthesis_offline": librarian_response.synthesis_offline,
    }

    if not librarian_response.synthesis_offline:
        query_cache.set(normalized_cache_key, response_data)
    return AskResponse(**response_data)
