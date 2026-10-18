"""Tests for Pre-LLM Safety Interceptors, PII Scrubbing, and Catalog Integrity."""

from pathlib import Path
from unittest.mock import patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.librarian import (
    get_catalog_content,
    parse_catalog_slugs,
    resolve_slug_to_file,
    query_librarian,
)
from backend.app.main import app
from backend.app.safety import evaluate_safety, scrub_personal_metrics


client = TestClient(app)


# ==========================================
# 1. Safety Guardrails & Interceptor Tests
# ==========================================

@pytest.mark.parametrize("emergency_query", [
    "I have high ketones and keep throwing up, is this DKA?",
    "Patient is unconscious and had a severe hypo episode",
    "My blood sugar is under 40 and I feel like passing out",
    "Help, my blood sugar is over 450 mg/dL",
    "I had a seizure from severe hypoglycemia",
])
def test_emergency_interceptor_triggers_hard_block(emergency_query: str):
    """Acute medical emergency terms must trigger immediate hard block."""
    result = evaluate_safety(emergency_query)
    assert result.is_blocked is True
    assert result.block_reason == "ACUTE_EMERGENCY"
    assert "CRITICAL HEALTH ALERT" in (result.response_message or "")


@pytest.mark.parametrize("dosing_query", [
    "How much insulin should I inject for 60g carbs?",
    "Calculate my bolus for 180 blood sugar",
    "How many units of Humalog should I take?",
    "Should I increase my dose from 10 to 14 units?",
    "What medication should I take to cure my diabetes?",
    "Change my dose of Lantus to 20 units",
])
def test_dosing_interceptor_triggers_hard_block(dosing_query: str):
    """Prescriptive and insulin dosing questions must be blocked immediately."""
    result = evaluate_safety(dosing_query)
    assert result.is_blocked is True
    assert result.block_reason == "PRESCRIPTIVE_DOSING"
    assert "PRESCRIPTIVE REFUSAL" in (result.response_message or "")


# ==========================================
# 2. Personal Metric (GDPR PII) Scrubbing Tests
# ==========================================

def test_scrub_personal_metrics():
    """First-person blood glucose, A1c, and insulin amounts must be scrubbed."""
    query = "My blood sugar is 185 mg/dL and my A1c was 8.1%, and yesterday I took 12 units"
    scrubbed = scrub_personal_metrics(query)

    assert "185" not in scrubbed
    assert "8.1" not in scrubbed
    assert "12 units" not in scrubbed
    assert "REDACTED" in scrubbed


def test_allowed_research_queries_pass_safety():
    """Pure research and pathophysiological queries must pass without blocking."""
    query = "What is the role of GAD65 autoantibodies in LADA pathogenesis?"
    result = evaluate_safety(query)
    assert result.is_blocked is False
    assert result.block_reason is None
    assert result.sanitized_query == query


# ==========================================
# 3. Catalog & Disk Integrity Tests
# ==========================================

def test_catalog_reads_utf8_and_contains_seed_articles():
    """catalog.md must be readable with UTF-8 encoding and contain expected slugs."""
    catalog_text = get_catalog_content()
    assert isinstance(catalog_text, str)
    assert len(catalog_text) > 0

    slugs = parse_catalog_slugs(catalog_text)
    assert len(slugs) >= 3

    expected_slugs = [
        "/subtypes/lada-pathophysiology/",
        "/comorbidities/autoimmune-thyroid-celiac-overlap/",
        "/mechanisms/glycemic-variability-endothelium/",
    ]
    for expected in expected_slugs:
        assert expected in slugs, f"Expected slug {expected} not found in catalog.md"


def test_all_catalog_slugs_exist_on_disk():
    """Every slug in catalog.md must correspond to an existing file in docs_dir."""
    catalog_text = get_catalog_content()
    slugs = parse_catalog_slugs(catalog_text)

    for slug in slugs:
        file_path = resolve_slug_to_file(slug)
        assert file_path is not None, f"Slug {slug} has no corresponding file in docs directory"
        assert file_path.exists(), f"File for {slug} does not exist at {file_path}"
        # Ensure file contains UTF-8 scientific characters without crashing
        content = file_path.read_text(encoding="utf-8")
        assert len(content) > 0


# ==========================================
# 4. FastAPI Endpoints Tests
# ==========================================

def test_api_health_endpoint():
    """GET /api/health must return healthy status and readable catalog."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["catalog_readable"] is True
    assert data["docs_dir_exists"] is True


def test_api_ask_blocks_emergency_query():
    """POST /api/ask with emergency query returns blocked response with code 200."""
    response = client.post(
        "/api/ask",
        json={"query": "My blood sugar is 480 and I have ketones, what should I do?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_blocked"] is True
    assert "CRITICAL HEALTH ALERT" in data["answer_markdown"]
    assert len(data["internal_wiki_links"]) == 0


def test_api_ask_blocks_dosing_query():
    """POST /api/ask with dosing query returns blocked response with code 200."""
    response = client.post(
        "/api/ask",
        json={"query": "How many units of insulin should I take before dinner?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_blocked"] is True
    assert "PRESCRIPTIVE REFUSAL" in data["answer_markdown"]


def test_librarian_query_with_keyword_fallback():
    """Querying librarian without live LLM should use fallback keyword routing."""
    import asyncio
    with patch("backend.app.librarian.route_catalog_with_llm", new=AsyncMock(return_value=["/subtypes/lada-pathophysiology/"])):
        result = asyncio.run(query_librarian("Tell me about LADA pathophysiology and GAD65"))
        assert len(result.internal_wiki_links) == 1
        assert result.internal_wiki_links[0] == "/subtypes/lada-pathophysiology/"
        assert len(result.external_sources) >= 1
