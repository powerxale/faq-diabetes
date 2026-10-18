"""FastAPI AI Librarian Service for Diabetes Literature Archive."""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.config import settings
from backend.app.librarian import get_catalog_content, query_librarian
from backend.app.safety import evaluate_safety

app = FastAPI(
    title="Diabetes Literature AI Librarian API",
    description="Read-only Karpathy llm-wiki AI Librarian for diabetes research",
    version="0.1.0",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# In-Memory Rate Limiting Middleware
class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests_per_minute: int = 30):
        super().__init__(app)
        self.max_requests = max_requests_per_minute
        self.request_records: Dict[str, List[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        # Only rate-limit API endpoints
        if request.url.path.startswith("/api/ask"):
            client_ip = request.client.host if request.client else "127.0.0.1"
            now = time.time()
            cutoff = now - 60.0

            # Filter old requests
            timestamps = [t for t in self.request_records[client_ip] if t > cutoff]
            if len(timestamps) >= self.max_requests:
                return Response(
                    content='{"detail": "Rate limit exceeded. Please wait a minute before querying again."}',
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    media_type="application/json",
                )

            timestamps.append(now)
            self.request_records[client_ip] = timestamps

        return await call_next(request)


app.add_middleware(RateLimitMiddleware, max_requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)


# In-Memory TTL Cache for identical queries
class QueryCache:
    def __init__(self, ttl_seconds: int = 3600):
        self.ttl = ttl_seconds
        self.cache: Dict[str, tuple[float, Dict[str, Any]]] = {}

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        if key in self.cache:
            timestamp, data = self.cache[key]
            if time.time() - timestamp < self.ttl:
                return data
            del self.cache[key]
        return None

    def set(self, key: str, data: Dict[str, Any]):
        self.cache[key] = (time.time(), data)


query_cache = QueryCache(ttl_seconds=settings.CACHE_TTL_SECONDS)


# Request and Response Models
class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000, description="User question about diabetes research")


class AskResponse(BaseModel):
    answer_markdown: str
    internal_wiki_links: List[str] = Field(default_factory=list)
    external_sources: List[Dict[str, Any]] = Field(default_factory=list)
    disclaimer: str
    is_blocked: bool = False
    cached: bool = False


class HealthResponse(BaseModel):
    status: str
    catalog_readable: bool
    catalog_path: str
    docs_dir_exists: bool


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    """Verify that catalog.md and docs dir are present and readable."""
    catalog_path = Path(settings.CATALOG_PATH)
    docs_dir = Path(settings.DOCS_DIR)

    readable = False
    try:
        content = get_catalog_content()
        readable = len(content) > 0
    except Exception:
        readable = False

    return HealthResponse(
        status="healthy" if readable else "degraded",
        catalog_readable=readable,
        catalog_path=str(catalog_path),
        docs_dir_exists=docs_dir.exists(),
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

    # 2. Check normalized in-memory TTL cache
    normalized_cache_key = safety.sanitized_query.lower()
    cached_result = query_cache.get(normalized_cache_key)
    if cached_result:
        cached_result["cached"] = True
        return AskResponse(**cached_result)

    # 3. Two-Step Catalog Routing & Grounded Synthesis
    try:
        librarian_response = await query_librarian(safety.sanitized_query)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Librarian engine error: {str(exc)}",
        )

    response_data = {
        "answer_markdown": librarian_response.answer_markdown,
        "internal_wiki_links": librarian_response.internal_wiki_links,
        "external_sources": librarian_response.external_sources,
        "disclaimer": librarian_response.disclaimer,
        "is_blocked": False,
        "cached": False,
    }

    # Store in TTL cache
    query_cache.set(normalized_cache_key, response_data)

    return AskResponse(**response_data)
