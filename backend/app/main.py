"""FastAPI AI Librarian Service for Diabetes Literature Archive."""

from __future__ import annotations

import logging
import time
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.config import settings
from backend.app.librarian import (
    get_catalog_content,
    parse_catalog_slugs,
    query_librarian,
)
from backend.app.safety import evaluate_safety

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Diabetes Literature AI Librarian API",
    description="Read-only Karpathy llm-wiki AI Librarian for diabetes research",
    version="0.1.0",
    docs_url="/docs" if settings.ENABLE_API_DOCS else None,
    redoc_url="/redoc" if settings.ENABLE_API_DOCS else None,
    openapi_url="/openapi.json" if settings.ENABLE_API_DOCS else None,
)

# Restrict accepted Host headers
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

# CORS Middleware (no credentials, explicit methods/headers)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach security headers and enforce request body size limits."""

    def __init__(self, app, max_body_bytes: int = 8192):
        super().__init__(app)
        self.max_body_bytes = max_body_bytes

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > self.max_body_bytes:
                    return Response(
                        content='{"detail": "Request payload too large."}',
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        media_type="application/json",
                    )
            except ValueError:
                return Response(
                    content='{"detail": "Invalid Content-Length header."}',
                    status_code=status.HTTP_400_BAD_REQUEST,
                    media_type="application/json",
                )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


app.add_middleware(SecurityHeadersMiddleware, max_body_bytes=settings.MAX_REQUEST_BODY_BYTES)


# Bounded In-Memory Rate Limiting Middleware (LRU eviction caps memory growth)
class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests_per_minute: int = 30, max_tracked_ips: int = 10000):
        super().__init__(app)
        self.max_requests = max_requests_per_minute
        self.max_tracked_ips = max_tracked_ips
        self.request_records: OrderedDict[str, list[float]] = OrderedDict()

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/ask"):
            client_ip = request.client.host if request.client else "127.0.0.1"
            now = time.time()
            cutoff = now - 60.0

            existing = self.request_records.get(client_ip, [])
            timestamps = [t for t in existing if t > cutoff]
            if len(timestamps) >= self.max_requests:
                self.request_records[client_ip] = timestamps
                self.request_records.move_to_end(client_ip)
                return Response(
                    content='{"detail": "Rate limit exceeded. Please wait a minute before querying again."}',
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    media_type="application/json",
                    headers={"Retry-After": "60"},
                )

            timestamps.append(now)
            self.request_records[client_ip] = timestamps
            self.request_records.move_to_end(client_ip)
            while len(self.request_records) > self.max_tracked_ips:
                self.request_records.popitem(last=False)

        return await call_next(request)


app.add_middleware(
    RateLimitMiddleware,
    max_requests_per_minute=settings.RATE_LIMIT_PER_MINUTE,
    max_tracked_ips=settings.MAX_RATE_LIMIT_IPS,
)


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


# Request and Response Models
class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000, description="User question about diabetes research")


class AskResponse(BaseModel):
    answer_markdown: str
    internal_wiki_links: list[str] = Field(default_factory=list)
    external_sources: list[dict[str, Any]] = Field(default_factory=list)
    disclaimer: str
    is_blocked: bool = False
    cached: bool = False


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

    # 1. Evaluate Pre-LLM Safety
    safety = evaluate_safety(query_text)
    if safety.is_blocked:
        return AskResponse(
            answer_markdown=safety.response_message or "Query blocked for clinical safety.",
            internal_wiki_links=[],
            external_sources=[],
            disclaimer="Automated safety block: Emergency triage or prescriptive advice requested.",
            is_blocked=True,
            cached=False,
        )

    # 2. Check normalized in-memory TTL cache (without mutating stored dict)
    normalized_cache_key = safety.sanitized_query.lower()
    cached_result = query_cache.get(normalized_cache_key)
    if cached_result:
        return AskResponse(**{**cached_result, "cached": True})

    # 3. Two-Step Catalog Routing & Grounded Synthesis
    try:
        librarian_response = await query_librarian(safety.sanitized_query)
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
        "external_sources": librarian_response.external_sources,
        "disclaimer": librarian_response.disclaimer,
        "is_blocked": False,
        "cached": False,
    }

    query_cache.set(normalized_cache_key, response_data)
    return AskResponse(**response_data)
