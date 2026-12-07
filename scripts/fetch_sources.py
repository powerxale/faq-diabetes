"""Programmatic Open Access Literature Harvester for Diabetes Wiki.

Queries Europe PMC, OpenAlex, and Crossref using the coverage matrix in
scripts/taxonomy.yaml, applies deterministic quality and retraction gates,
extracts structured sections from JATS full-text XML, and writes standardized
raw/<slug>.md extracts tracked in raw/manifest.json.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import ipaddress
import json
import logging
import math
import os
import re
import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Self
from urllib.parse import urlsplit

import httpx
import yaml
from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

logger = logging.getLogger("fetch_sources")

REPO_ROOT = Path(__file__).resolve().parent.parent
TAXONOMY_PATH = REPO_ROOT / "scripts" / "taxonomy.yaml"
RAW_DIR = REPO_ROOT / "raw"
MANIFEST_PATH = RAW_DIR / "manifest.json"
CATALOG_PATH = REPO_ROOT / "frontend" / "src" / "content" / "docs" / "catalog.md"

TIER1_JOURNALS: set[str] = {
    "diabetes care",
    "diabetologia",
    "the lancet diabetes & endocrinology",
    "lancet diabetes endocrinol",
    "nature reviews endocrinology",
    "nat rev endocrinol",
    "endocrine reviews",
    "endocr rev",
    "new england journal of medicine",
    "n engl j med",
    "the lancet",
    "lancet",
    "jama",
    "diabetes",
    "physiological reviews",
    "physiol rev",
    "cochrane database of systematic reviews",
    "cochrane database syst rev",
    "kidney international",
    "kidney int",
    "circulation",
    "journal of clinical endocrinology and metabolism",
    "j clin endocrinol metab",
    "the journal of clinical endocrinology and metabolism",
    "hepatology",
    "cell metabolism",
    "cell metab",
    "nature medicine",
    "nat med",
    "bmj",
    "journal of hepatology",
    "j hepatol",
    "diabetes, obesity and metabolism",
    "diabetes obes metab",
}

EXCLUDED_PUB_TYPES: set[str] = {
    "case reports",
    "letter",
    "comment",
    "editorial",
    "news",
    "published erratum",
    "retraction of publication",
    "retracted publication",
    "biography",
    "interview",
    "lecture",
    "historical article",
}

VALID_STUDY_TYPES: set[str] = {
    "Systematic Review / Meta-Analysis",
    "Randomized Controlled Trial (RCT)",
    "Prospective Cohort Study",
    "Observational / Cross-Sectional",
    "Pathophysiology Review",
    "Clinical Consensus Statement",
}

PRIORITY_ORDER: dict[str, int] = {"P0": 0, "P1": 1, "P2": 2}


def normalize_doi(doi: str | None) -> str:
    """Normalize a DOI string into canonical lowercase 10.xxxx/... form."""
    if not doi:
        return ""
    cleaned = doi.strip()
    cleaned = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^doi:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip().lower()


def slugify(text: str, max_len: int = 72) -> str:
    """Convert text into an ASCII kebab-case filename slug."""
    ascii_text = text.lower()
    ascii_text = re.sub(r"[^a-z0-9]+", "-", ascii_text)
    parts = [p for p in ascii_text.split("-") if p]
    joined = "-".join(parts)
    if len(joined) > max_len:
        joined = joined[:max_len].rstrip("-")
    return joined or "untitled-source"


def compute_sha256(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_taxonomy(taxonomy_path: Path = TAXONOMY_PATH) -> list[dict[str, Any]]:
    """Load topic definitions from scripts/taxonomy.yaml."""
    if not taxonomy_path.exists():
        raise FileNotFoundError(f"Taxonomy file not found: {taxonomy_path}")
    data = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8")) or {}
    topics = data.get("topics", [])
    if not isinstance(topics, list):
        raise TypeError("taxonomy.yaml 'topics' field must be a list")
    return topics


def load_manifest(manifest_path: Path = MANIFEST_PATH) -> dict[str, Any]:
    """Load raw/manifest.json or return an initialized empty ledger."""
    if not manifest_path.exists():
        return {"version": 1, "updated_at": utc_now_iso(), "entries": {}}
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if "entries" not in data or not isinstance(data["entries"], dict):
        data["entries"] = {}
    return data


def save_manifest(manifest_path: Path, data: dict[str, Any]) -> None:
    """Persist raw/manifest.json with UTF-8 encoding."""
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    data["version"] = data.get("version", 1)
    data["updated_at"] = utc_now_iso()
    manifest_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def upsert_manifest_entry(
    manifest: dict[str, Any],
    key: str,
    entry_data: dict[str, Any],
    topic_id: str = "",
) -> dict[str, Any]:
    """Insert or merge a manifest entry, preserving existing ingest_status."""
    entries = manifest.setdefault("entries", {})
    existing = entries.get(key)
    if existing:
        existing_topics = list(existing.get("topic_ids") or [])
        if topic_id and topic_id not in existing_topics:
            existing_topics.append(topic_id)
        existing["topic_ids"] = existing_topics
        for k, v in entry_data.items():
            if k in {"topic_ids", "ingest_status", "ingested_into_slugs"}:
                continue
            if v not in (None, "", []):
                existing.setdefault(k, v)
        return existing

    topic_ids = list(entry_data.get("topic_ids") or [])
    if topic_id and topic_id not in topic_ids:
        topic_ids.append(topic_id)
    new_entry = {
        **entry_data,
        "topic_ids": topic_ids,
        "ingest_status": entry_data.get("ingest_status", "pending"),
        "ingested_into_slugs": entry_data.get("ingested_into_slugs", []),
    }
    entries[key] = new_entry
    return new_entry


def _validate_https_public_url(url: str) -> None:
    """Reject non-HTTPS URLs and redirects pointing to private/loopback hosts."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"Blocked non-HTTPS or malformed URL: {url}")
    try:
        ip = ipaddress.ip_address(parsed.hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError(f"Blocked non-public IP redirect target: {parsed.hostname}")
    except ValueError as exc:
        if "Blocked" in str(exc):
            raise
        if parsed.hostname.lower() in {"localhost", "localhost.localdomain"}:
            raise ValueError("Blocked localhost redirect target") from exc


def _enforce_https_redirect(response: httpx.Response) -> None:
    if response.is_redirect:
        location = response.headers.get("location")
        if location:
            target = str(response.url.join(location))
            _validate_https_public_url(target)


class RateLimitedClient:
    """Polite HTTP client with rate limiting, HTTPS-only redirects, and exponential backoff."""

    def __init__(
        self,
        min_interval: float = 0.35,
        timeout: float | httpx.Timeout | None = None,
        max_retries: int = 4,
    ) -> None:
        contact = os.environ.get("HARVESTER_CONTACT_EMAIL", "").strip()
        ua = "DiabetesLiteratureWikiHarvester/1.0"
        if contact:
            ua += f" (mailto:{contact})"
        self.contact_email = contact
        self.min_interval = min_interval
        self.max_retries = max_retries
        self._last_request_ts = 0.0
        effective_timeout = timeout if timeout is not None else httpx.Timeout(60.0, connect=15.0)
        self._client = httpx.Client(
            timeout=effective_timeout,
            follow_redirects=True,
            headers={"User-Agent": ua},
            event_hooks={"response": [_enforce_https_redirect]},
        )

    def get_bounded_text(self, url: str, max_bytes: int) -> str | None:
        """Stream an HTTPS response body while enforcing a hard byte ceiling."""
        _validate_https_public_url(url)
        elapsed = time.monotonic() - self._last_request_ts
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_request_ts = time.monotonic()

        with self._client.stream("GET", url) as resp:
            if resp.status_code != 200:
                return None
            declared = resp.headers.get("content-length")
            if declared and declared.isdigit() and int(declared) > max_bytes:
                raise ValueError(f"XML payload exceeds {max_bytes // (1024 * 1024)} MB safety limit")
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_bytes():
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"XML payload exceeds {max_bytes // (1024 * 1024)} MB safety limit")
                chunks.append(chunk)
            encoding = resp.encoding or "utf-8"
            return b"".join(chunks).decode(encoding, errors="replace")

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def get(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        _validate_https_public_url(url)
        last_exc: Exception | None = None
        for attempt in range(self.max_retries):
            elapsed = time.monotonic() - self._last_request_ts
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)
            try:
                self._last_request_ts = time.monotonic()
                resp = self._client.get(url, params=params)
                if resp.status_code in {429, 500, 502, 503, 504}:
                    wait = (2**attempt) * 0.8
                    logger.warning("HTTP %s from %s; retrying in %.1fs", resp.status_code, url, wait)
                    time.sleep(wait)
                    continue
                return resp
            except httpx.TransportError as exc:
                last_exc = exc
                wait = (2**attempt) * 0.8
                logger.warning("Transport error on %s (%s); retrying in %.1fs", url, exc, wait)
                time.sleep(wait)
        if last_exc:
            raise last_exc
        return resp  # type: ignore[possibly-undefined]

    def close(self) -> None:
        self._client.close()


class EuropePMCClient:
    """Europe PMC REST API client for search and JATS full-text XML."""

    BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"

    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http

    def search(
        self,
        query: str,
        page_size: int = 25,
        sort: str = "CITED desc",
        open_access_only: bool = True,
        min_year: int | None = None,
    ) -> list[dict[str, Any]]:
        effective_query = f"({query})"
        if min_year is not None:
            current_year = datetime.datetime.now().year + 1
            effective_query += f" AND PUB_YEAR:[{min_year} TO {current_year}]"
        if open_access_only:
            effective_query += " AND OPEN_ACCESS:y AND HAS_FT:y"

        params = {
            "query": effective_query,
            "format": "json",
            "resultType": "core",
            "pageSize": page_size,
            "sort": sort,
        }
        resp = self.http.get(f"{self.BASE_URL}/search", params=params)
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("resultList", {}).get("result", []) or []

    def fetch_by_doi(self, doi: str) -> dict[str, Any] | None:
        norm = normalize_doi(doi)
        if not norm:
            return None
        results = self.search(f'DOI:"{norm}"', page_size=5, sort="", open_access_only=False)
        for rec in results:
            if normalize_doi(rec.get("doi")) == norm:
                return rec
        return results[0] if results else None

    def fetch_fulltext_xml(self, pmcid: str) -> str | None:
        clean_pmcid = pmcid.strip().upper()
        if not clean_pmcid or not re.match(r"^PMC[0-9]+$", clean_pmcid):
            return None
        url = f"{self.BASE_URL}/{clean_pmcid}/fullTextXML"
        text = self.http.get_bounded_text(url, MAX_XML_BYTES)
        if not text:
            return None
        if "<article" not in text and "<body" not in text:
            return None
        return text


class OpenAlexClient:
    """OpenAlex REST client for citation metrics, FWCI, and retraction status."""

    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http

    def enrich_dois(self, dois: Iterable[str]) -> dict[str, dict[str, Any]]:
        unique_dois = sorted({normalize_doi(d) for d in dois if normalize_doi(d)})
        enriched: dict[str, dict[str, Any]] = {}
        chunk_size = 25
        for i in range(0, len(unique_dois), chunk_size):
            chunk = unique_dois[i : i + chunk_size]
            filter_val = "|".join(f"https://doi.org/{d}" for d in chunk)
            params: dict[str, Any] = {
                "filter": f"doi:{filter_val}",
                "per-page": len(chunk),
                "select": "doi,cited_by_count,is_retracted,fwci,open_access,primary_location",
            }
            if self.http.contact_email:
                params["mailto"] = self.http.contact_email
            try:
                resp = self.http.get(self.BASE_URL, params=params)
                if resp.status_code != 200:
                    logger.warning("OpenAlex returned HTTP %s; continuing without batch chunk", resp.status_code)
                    continue
                for work in resp.json().get("results", []) or []:
                    norm = normalize_doi(work.get("doi"))
                    if norm:
                        enriched[norm] = work
            except (httpx.HTTPError, ValueError, KeyError, RuntimeError) as exc:
                logger.warning("OpenAlex enrichment failed (%s); continuing", exc)
        return enriched


class CrossrefClient:
    """Crossref REST client for secondary DOI and retraction verification."""

    BASE_URL = "https://api.crossref.org/works"

    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http

    def verify_doi(self, doi: str) -> dict[str, Any] | None:
        norm = normalize_doi(doi)
        if not norm:
            return None
        params: dict[str, Any] = {}
        if self.http.contact_email:
            params["mailto"] = self.http.contact_email
        try:
            resp = self.http.get(f"{self.BASE_URL}/{norm}", params=params or None)
            if resp.status_code != 200:
                return None
            return resp.json().get("message")
        except (httpx.HTTPError, ValueError, KeyError, RuntimeError) as exc:
            logger.warning("Crossref check failed for %s (%s)", norm, exc)
            return None

    @staticmethod
    def is_retracted(message: dict[str, Any] | None) -> bool:
        if not message:
            return False
        for upd in message.get("update-to", []) or []:
            if "retract" in str(upd.get("type", "")).lower():
                return True
        relation = message.get("relation", {}) or {}
        return "is-retracted-by" in relation


def _extract_pub_types(epmc_record: dict[str, Any]) -> list[str]:
    pub_list = epmc_record.get("pubTypeList", {}) or {}
    raw = pub_list.get("pubType", []) or []
    if isinstance(raw, str):
        return [raw.lower()]
    return [str(pt).strip().lower() for pt in raw if pt]


def _extract_mesh_descriptors(epmc_record: dict[str, Any]) -> set[str]:
    mesh_list = epmc_record.get("meshHeadingList", {}) or {}
    headings = mesh_list.get("meshHeading", []) or []
    descriptors: set[str] = set()
    for item in headings:
        if isinstance(item, dict) and item.get("descriptorName"):
            descriptors.add(str(item["descriptorName"]).strip().lower())
    return descriptors


def _extract_journal_title(epmc_record: dict[str, Any]) -> str:
    journal_info = epmc_record.get("journalInfo", {}) or {}
    journal = journal_info.get("journal", {}) or {}
    return str(journal.get("title") or journal.get("medlineAbbreviation") or epmc_record.get("journalTitle") or "").strip()


def classify_study_type(epmc_record: dict[str, Any]) -> str:
    """Map Europe PMC pubTypes and title signals onto the 6 canonical schema enums."""
    pub_types = set(_extract_pub_types(epmc_record))
    title = str(epmc_record.get("title") or "").lower()
    journal = _extract_journal_title(epmc_record).lower()

    if (
        pub_types & {"practice guideline", "guideline", "consensus development conference"}
        or any(tok in title for tok in ("consensus statement", "standards of care", "clinical practice guideline", "position statement", "consensus report"))
    ):
        return "Clinical Consensus Statement"

    if (
        pub_types & {"meta-analysis", "systematic review"}
        or "cochrane" in journal
        or "systematic review" in title
        or "meta-analysis" in title
    ):
        return "Systematic Review / Meta-Analysis"

    if pub_types & {"randomized controlled trial", "clinical trial, phase iii", "clinical trial, phase iv", "controlled clinical trial"}:
        return "Randomized Controlled Trial (RCT)"

    if (pub_types & {"observational study", "multicenter study"}) and any(
        tok in title for tok in ("cohort", "prospective", "longitudinal", "follow-up")
    ):
        return "Prospective Cohort Study"

    if pub_types & {"observational study", "comparative study"} or any(
        tok in title for tok in ("cross-sectional", "case-control", "observational", "retrospective")
    ):
        return "Observational / Cross-Sectional"

    return "Pathophysiology Review"


def evaluate_candidate(
    epmc_record: dict[str, Any],
    openalex_data: dict[str, Any] | None,
    crossref_data: dict[str, Any] | None,
    topic: dict[str, Any],
    *,
    open_access_only: bool = True,
    allow_preprints: bool = False,
) -> tuple[bool, float, str, str]:
    """Apply deterministic quality, retraction, and OA gates.

    Returns (accepted, quality_score, study_type, reason).
    """
    norm_doi = normalize_doi(epmc_record.get("doi"))
    if not norm_doi:
        return False, 0.0, "", "missing_doi"

    pub_types = _extract_pub_types(epmc_record)
    pub_type_set = set(pub_types)

    if (
        (openalex_data and openalex_data.get("is_retracted") is True)
        or CrossrefClient.is_retracted(crossref_data)
        or "retracted publication" in pub_type_set
    ):
        return False, 0.0, "", "retracted"

    excluded_hits = pub_type_set & EXCLUDED_PUB_TYPES
    if excluded_hits:
        return False, 0.0, "", f"excluded_pub_type:{min(excluded_hits)}"

    src = str(epmc_record.get("source") or "").upper()
    if (src == "PPR" or "preprint" in pub_type_set) and not allow_preprints:
        return False, 0.0, "", "preprint_excluded"

    is_oa_fulltext = (
        str(epmc_record.get("isOpenAccess") or "").upper() == "Y"
        and bool(epmc_record.get("pmcid"))
    )
    if open_access_only and not is_oa_fulltext:
        return False, 0.0, "", "not_open_access_fulltext"

    if not topic.get("allow_preclinical", False):
        mesh = _extract_mesh_descriptors(epmc_record)
        if "animals" in mesh and "humans" not in mesh:
            return False, 0.0, "", "animal_only_preclinical"

    has_abstract = bool(str(epmc_record.get("abstractText") or "").strip())
    if not has_abstract and not is_oa_fulltext:
        return False, 0.0, "", "no_text_content"

    study_type = classify_study_type(epmc_record)
    required_types = set(topic.get("required_study_types") or [])

    # Composite quality score (0-100)
    if study_type in required_types:
        tier_score = 30.0
    elif study_type in {"Clinical Consensus Statement", "Systematic Review / Meta-Analysis", "Randomized Controlled Trial (RCT)"}:
        tier_score = 24.0
    elif study_type in {"Prospective Cohort Study", "Pathophysiology Review"}:
        tier_score = 18.0
    else:
        tier_score = 12.0

    journal = _extract_journal_title(epmc_record).lower()
    if journal in TIER1_JOURNALS:
        journal_score = 20.0
    elif src == "MED" or str(epmc_record.get("inEPMC") or "").upper() == "Y":
        journal_score = 8.0
    else:
        journal_score = 0.0

    epmc_cites = int(epmc_record.get("citedByCount") or 0)
    oa_cites = int((openalex_data or {}).get("cited_by_count") or 0)
    cited_by = max(epmc_cites, oa_cites)
    citation_score = min(25.0, 7.0 * math.log10(cited_by + 1))

    oa_score = 15.0 if is_oa_fulltext else 0.0

    try:
        year = int(epmc_record.get("pubYear") or 0)
    except (TypeError, ValueError):
        year = 0
    if year >= 2022:
        recency_score = 10.0
    elif year >= 2019:
        recency_score = 6.0
    else:
        recency_score = 2.0

    total_score = round(tier_score + journal_score + citation_score + oa_score + recency_score, 2)
    return True, total_score, study_type, "accepted"


def _clean_xml_text(elem: Any | None) -> str:
    """Recursively extract readable text from a JATS XML element."""
    if elem is None:
        return ""
    parts: list[str] = []

    def _walk(node: Any) -> None:
        tag = node.tag.split("}")[-1].lower()
        if tag in {"xref", "ext-link"} and not (node.text or "").strip():
            # Skip empty citation markers, keep tail text
            if node.tail:
                parts.append(node.tail)
            return
        if tag == "xref":
            # Drop numeric/author bracket noise like [12] but preserve tail
            if node.tail:
                parts.append(node.tail)
            return
        if node.text:
            parts.append(node.text)
        for child in node:
            _walk(child)
        if tag in {"p", "title", "sec", "list-item"}:
            parts.append("\n\n")
        if node.tail:
            parts.append(node.tail)

    _walk(elem)
    text = "".join(parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _truncate_text(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    last_para = cut.rfind("\n\n")
    if last_para > int(limit * 0.6):
        cut = cut[:last_para]
    return cut.rstrip() + "\n\n[...truncated to curator context budget...]"


MAX_XML_BYTES = 15 * 1024 * 1024


def parse_jats_xml(xml_text: str, max_chars: int = 28000) -> dict[str, str]:
    """Parse PMC JATS XML into structured Markdown sections using defusedxml."""
    if len(xml_text.encode("utf-8")) > MAX_XML_BYTES:
        raise ValueError("XML payload exceeds 15 MB safety limit")
    root = SafeET.fromstring(xml_text)

    abstract_elems = root.findall(".//abstract")
    abstract_parts = [_clean_xml_text(ab) for ab in abstract_elems]
    abstract = "\n\n".join(p for p in abstract_parts if p)

    methods_chunks: list[str] = []
    results_chunks: list[str] = []
    discussion_chunks: list[str] = []
    other_chunks: list[str] = []

    body = root.find(".//body")
    if body is not None:
        for sec in body.findall("./sec"):
            sec_type = str(sec.attrib.get("sec-type", "")).lower()
            title_el = sec.find("./title")
            sec_title = _clean_xml_text(title_el) if title_el is not None else ""
            title_lower = sec_title.lower()

            # Remove top title from body extraction so we don't duplicate heading
            sec_paragraphs: list[str] = []
            for child in sec:
                if child is title_el:
                    continue
                txt = _clean_xml_text(child)
                if txt:
                    sec_paragraphs.append(txt)
            sec_body = "\n\n".join(sec_paragraphs)
            if not sec_body:
                continue

            heading_prefix = f"### {sec_title}\n\n" if sec_title else ""
            block = f"{heading_prefix}{sec_body}"

            if any(k in sec_type or k in title_lower for k in ("method", "material", "patient", "cohort", "design", "search strategy", "eligibility")):
                methods_chunks.append(block)
            elif any(k in sec_type or k in title_lower for k in ("result", "finding", "outcome")):
                results_chunks.append(block)
            elif any(k in sec_type or k in title_lower for k in ("discussion", "limitation", "conclusion", "interpretation")):
                discussion_chunks.append(block)
            else:
                other_chunks.append(block)

        # Handle bodies without <sec> wrappers (rare)
        if not any([methods_chunks, results_chunks, discussion_chunks, other_chunks]):
            fallback = _clean_xml_text(body)
            if fallback:
                other_chunks.append(fallback)

    table_lines: list[str] = []
    for tw in root.findall(".//table-wrap"):
        label = _clean_xml_text(tw.find("./label"))
        caption = _clean_xml_text(tw.find("./caption"))
        if label or caption:
            prefix = f"**{label}:** " if label else ""
            table_lines.append(f"- {prefix}{caption}".strip())

    # Allocate context budget across sections proportionally
    sections = {
        "abstract": abstract,
        "methods": "\n\n".join(methods_chunks),
        "results": "\n\n".join(results_chunks),
        "discussion": "\n\n".join(discussion_chunks),
        "other_body": "\n\n".join(other_chunks),
        "tables": "\n".join(table_lines[:15]),
    }

    total_len = sum(len(v) for v in sections.values())
    if total_len > max_chars:
        budgets = {
            "abstract": min(len(sections["abstract"]), int(max_chars * 0.14)),
            "methods": int(max_chars * 0.22),
            "results": int(max_chars * 0.26),
            "discussion": int(max_chars * 0.20),
            "other_body": int(max_chars * 0.30 if not sections["results"] else max_chars * 0.12),
            "tables": int(max_chars * 0.08),
        }
        for key, budget in budgets.items():
            if sections[key]:
                sections[key] = _truncate_text(sections[key], max(400, budget))

    return sections


def _clean_html_tags(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def _format_authors(epmc_record: dict[str, Any]) -> str:
    author_str = str(epmc_record.get("authorString") or "").strip()
    if not author_str:
        return "Unspecified Authors et al."
    parts = [p.strip() for p in author_str.rstrip(".").split(",") if p.strip()]
    if len(parts) > 3:
        return ", ".join(parts[:3]) + ", et al."
    return ", ".join(parts)


def _extract_license(epmc_record: dict[str, Any]) -> str:
    # Europe PMC sometimes includes license info or open access status
    if epmc_record.get("license"):
        return str(epmc_record["license"])
    if str(epmc_record.get("isOpenAccess") or "").upper() == "Y":
        return "PMC Open Access Subset"
    return "Unspecified"


def render_raw_markdown(
    epmc_record: dict[str, Any],
    openalex_data: dict[str, Any] | None,
    study_type: str,
    quality_score: float,
    sections: dict[str, str],
    topic: dict[str, Any],
    access_level: str,
) -> str:
    """Render standardized raw/<slug>.md with YAML frontmatter and extracted text."""
    norm_doi = normalize_doi(epmc_record.get("doi"))
    year_raw = epmc_record.get("pubYear") or 0
    try:
        year = int(year_raw)
    except (TypeError, ValueError):
        year = 0

    epmc_cites = int(epmc_record.get("citedByCount") or 0)
    oa_cites = int((openalex_data or {}).get("cited_by_count") or 0)

    frontmatter = {
        "title": _clean_html_tags(str(epmc_record.get("title") or "Untitled")),
        "authors": _format_authors(epmc_record),
        "year": year,
        "journal": _extract_journal_title(epmc_record) or "Unspecified Journal",
        "study_type": study_type,
        "doi": norm_doi,
        "url_or_doi": f"https://doi.org/{norm_doi}",
        "pmid": str(epmc_record.get("pmid") or ""),
        "pmcid": str(epmc_record.get("pmcid") or ""),
        "access_level": access_level,
        "license": _extract_license(epmc_record),
        "cited_by_count": max(epmc_cites, oa_cites),
        "quality_score": quality_score,
        "topic_ids": [topic["id"]],
        "target_category": topic["category"],
        "diabetes_subtypes": topic.get("diabetes_subtypes", ["General"]),
        "affected_systems": topic.get("affected_systems", []),
        "fetched_at": utc_now_iso(),
    }

    fm_yaml = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()

    mesh_terms = sorted(_extract_mesh_descriptors(epmc_record))
    abstract_text = sections.get("abstract") or _clean_html_tags(str(epmc_record.get("abstractText") or ""))

    body_parts = [
        f"---\n{fm_yaml}\n---\n",
        f"# {frontmatter['title']}\n",
        "## Abstract\n",
        abstract_text or "(No abstract provided.)",
    ]

    if sections.get("methods"):
        body_parts.extend(["\n## Study Design, Methods & Cohort\n", sections["methods"]])
    if sections.get("results"):
        body_parts.extend(["\n## Key Quantitative Results\n", sections["results"]])
    if sections.get("discussion"):
        body_parts.extend(["\n## Discussion, Limitations & Conflicting Evidence\n", sections["discussion"]])
    if sections.get("other_body"):
        body_parts.extend(["\n## Detailed Review & Mechanistic Sections\n", sections["other_body"]])
    if sections.get("tables"):
        body_parts.extend(["\n## Key Table & Figure Captions\n", sections["tables"]])

    body_parts.extend(
        [
            "\n## Curator Notes\n",
            f"- **Target Wiki Slugs:** {', '.join(topic.get('target_wiki_slugs', [])) or 'TBD'}",
            f"- **Contrasting Evidence Reminder:** {topic.get('contrasting_evidence_note', 'Preserve study-level differences.')}",
            f"- **MeSH Descriptors:** {', '.join(mesh_terms[:15]) or 'None indexed'}",
        ]
    )

    return "\n".join(body_parts).rstrip() + "\n"


def _compute_topic_counts(
    topics: list[dict[str, Any]],
    manifest: dict[str, Any],
    catalog_text: str,
) -> dict[str, dict[str, Any]]:
    """Compute raw source and published wiki counts per topic."""
    entries = manifest.get("entries", {})
    counts: dict[str, dict[str, Any]] = {}
    for topic in topics:
        tid = topic["id"]
        raw_entries = [e for e in entries.values() if tid in (e.get("topic_ids") or [])]
        pending = sum(1 for e in raw_entries if e.get("ingest_status") == "pending")
        ingested = sum(1 for e in raw_entries if e.get("ingest_status") == "ingested")
        slugs = topic.get("target_wiki_slugs", [])
        published = any(slug in catalog_text for slug in slugs)
        counts[tid] = {
            "raw_total": len(raw_entries),
            "pending": pending,
            "ingested": ingested,
            "published": published,
        }
    return counts


def harvest_topic(
    topic: dict[str, Any],
    epmc: EuropePMCClient,
    openalex: OpenAlexClient,
    crossref: CrossrefClient,
    manifest: dict[str, Any],
    raw_dir: Path,
    *,
    limit: int = 3,
    open_access_only: bool = True,
    allow_preprints: bool = False,
    dry_run: bool = False,
) -> dict[str, int]:
    """Search, rank, verify, and save raw sources for one taxonomy topic."""
    tid = topic["id"]
    queries = topic.get("queries", {})
    recent_q = queries.get("recent_synthesis", "")
    landmark_q = queries.get("landmark_or_mechanism", "")

    candidates_by_doi: dict[str, dict[str, Any]] = {}
    recent_year_cutoff = datetime.datetime.now().year - 6

    if recent_q:
        for rec in epmc.search(recent_q, page_size=20, sort="CITED desc", open_access_only=open_access_only, min_year=recent_year_cutoff):
            doi = normalize_doi(rec.get("doi"))
            if doi and doi not in candidates_by_doi:
                candidates_by_doi[doi] = rec

    if landmark_q:
        for rec in epmc.search(landmark_q, page_size=20, sort="CITED desc", open_access_only=open_access_only):
            doi = normalize_doi(rec.get("doi"))
            if doi and doi not in candidates_by_doi:
                candidates_by_doi[doi] = rec

    oa_map = openalex.enrich_dois(candidates_by_doi.keys())

    ranked: list[tuple[float, str, str, dict[str, Any], dict[str, Any] | None]] = []
    rejected_reasons: dict[str, int] = {}

    for doi, rec in candidates_by_doi.items():
        oa = oa_map.get(doi)
        accepted, score, study_type, reason = evaluate_candidate(
            rec,
            oa,
            None,
            topic,
            open_access_only=open_access_only,
            allow_preprints=allow_preprints,
        )
        if accepted:
            ranked.append((score, doi, study_type, rec, oa))
        else:
            rejected_reasons[reason] = rejected_reasons.get(reason, 0) + 1

    ranked.sort(key=lambda item: item[0], reverse=True)

    stats = {"saved": 0, "reused": 0, "skipped_no_xml": 0, "rejected": sum(rejected_reasons.values())}
    print(f"\n=== Topic: {tid} ({topic['priority']}) | Candidates: {len(candidates_by_doi)} | Accepted: {len(ranked)} | Rejected: {stats['rejected']} ===")
    if rejected_reasons:
        summary_rej = ", ".join(f"{k}={v}" for k, v in sorted(rejected_reasons.items()))
        print(f"  Rejection breakdown: {summary_rej}")

    processed_for_topic = 0
    for score, doi, study_type, rec, oa in ranked:
        if processed_for_topic >= limit:
            break

        title_clean = _clean_html_tags(str(rec.get("title") or "Untitled"))
        existing = manifest.get("entries", {}).get(doi)
        if existing:
            existing_file = raw_dir / Path(existing["raw_file"]).name
            if existing_file.exists():
                if not dry_run:
                    upsert_manifest_entry(manifest, doi, {}, topic_id=tid)
                stats["reused"] += 1
                processed_for_topic += 1
                print(f"  [REUSE] {score:5.1f} | {study_type} | {doi} | {title_clean[:70]}")
                continue

        # Secondary Crossref retraction check on shortlisted candidates
        cr_msg = crossref.verify_doi(doi)
        if CrossrefClient.is_retracted(cr_msg):
            stats["rejected"] += 1
            print(f"  [REJECT:retracted-crossref] {doi}")
            continue

        if dry_run:
            pmcid = rec.get("pmcid") or "none"
            print(f"  [DRY-RUN] {score:5.1f} | {study_type} | {pmcid} | {doi} | {title_clean[:68]}")
            processed_for_topic += 1
            continue

        pmcid = str(rec.get("pmcid") or "").strip()
        try:
            xml_text = epmc.fetch_fulltext_xml(pmcid) if pmcid else None
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("JATS XML fetch failed for %s (%s)", pmcid, exc)
            xml_text = None
        if xml_text:
            try:
                sections = parse_jats_xml(xml_text)
                access_level = "full_text_oa"
            except (DefusedXmlException, SafeET.ParseError, ValueError) as exc:
                logger.warning("JATS XML parse failed for %s (%s)", pmcid, exc)
                xml_text = None

        if not xml_text:
            if open_access_only:
                stats["skipped_no_xml"] += 1
                print(f"  [SKIP:no-oa-xml] {pmcid or doi} | {title_clean[:65]}")
                continue
            sections = {"abstract": _clean_html_tags(str(rec.get("abstractText") or ""))}
            access_level = "abstract_only"

        year_val = rec.get("pubYear") or "0000"
        base_slug = slugify(f"{year_val}-{title_clean}")
        out_path = raw_dir / f"{base_slug}.md"
        if out_path.exists():
            # Avoid filename collision across distinct DOIs with similar titles
            short_hash = hashlib.sha256(doi.encode("utf-8")).hexdigest()[:6]
            out_path = raw_dir / f"{base_slug}-{short_hash}.md"

        rendered = render_raw_markdown(rec, oa, study_type, score, sections, topic, access_level)
        raw_dir.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")

        upsert_manifest_entry(
            manifest,
            doi,
            {
                "doi": doi,
                "pmid": str(rec.get("pmid") or ""),
                "pmcid": pmcid,
                "title": title_clean,
                "authors": _format_authors(rec),
                "year": int(rec.get("pubYear") or 0) if str(rec.get("pubYear") or "").isdigit() else 0,
                "journal": _extract_journal_title(rec),
                "study_type": study_type,
                "access_level": access_level,
                "quality_score": score,
                "raw_file": f"raw/{out_path.name}",
                "sha256": compute_sha256(rendered),
                "fetched_at": utc_now_iso(),
            },
            topic_id=tid,
        )
        stats["saved"] += 1
        processed_for_topic += 1
        print(f"  [SAVED] {score:5.1f} | {access_level} | {study_type} | raw/{out_path.name}")

    return stats


def print_topics_table(topics: list[dict[str, Any]], manifest: dict[str, Any], catalog_path: Path) -> None:
    catalog_text = catalog_path.read_text(encoding="utf-8") if catalog_path.exists() else ""
    counts = _compute_topic_counts(topics, manifest, catalog_text)
    print(f"{'Topic ID':45} {'Cat':14} {'Pri':3} {'Raw/Min':8} {'Wiki'}")
    print("-" * 86)
    for t in topics:
        c = counts[t["id"]]
        wiki_flag = "PUBLISHED" if c["published"] else "missing"
        raw_str = f"{c['raw_total']}/{t.get('min_sources', 2)}"
        print(f"{t['id']:45} {t['category']:14} {t['priority']:3} {raw_str:8} {wiki_flag}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Programmatic Open Access diabetes literature harvester.")
    parser.add_argument("--list-topics", action="store_true", help="List all taxonomy topics and current coverage.")
    parser.add_argument("--topic", action="append", default=[], help="Specific topic ID(s) to harvest.")
    parser.add_argument("--fill-gaps", action="store_true", help="Auto-select uncovered topics below min_sources.")
    parser.add_argument("--priority", choices=["P0", "P1", "P2"], help="Filter --fill-gaps by priority.")
    parser.add_argument("--max-topics", type=int, default=5, help="Max topics to process in --fill-gaps mode.")
    parser.add_argument("--limit", type=int, default=3, help="Target sources per topic.")
    parser.add_argument("--doi", help="Fetch a single paper by DOI (requires --topic).")
    parser.add_argument("--dry-run", action="store_true", help="Rank candidates without writing files or manifest.")
    parser.add_argument("--allow-abstract-only", action="store_true", help="Allow paywalled abstract-only fallback when OA full text is unavailable.")
    parser.add_argument("--allow-preprints", action="store_true", help="Include preprints (excluded by default).")
    parser.add_argument("--mark-ingested", help="Mark a manifest DOI as ingested into the wiki.")
    parser.add_argument("--wiki-slug", action="append", default=[], help="Target wiki slug(s) for --mark-ingested.")

    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="[%(levelname)s] %(message)s")

    topics = load_taxonomy(TAXONOMY_PATH)
    topics_by_id = {t["id"]: t for t in topics}
    manifest = load_manifest(MANIFEST_PATH)

    if args.list_topics:
        print_topics_table(topics, manifest, CATALOG_PATH)
        return 0

    if args.mark_ingested:
        norm = normalize_doi(args.mark_ingested)
        entry = manifest.get("entries", {}).get(norm)
        if not entry:
            print(f"[ERROR] DOI not found in {MANIFEST_PATH}: {norm}")
            return 1
        entry["ingest_status"] = "ingested"
        slugs = list(entry.get("ingested_into_slugs") or [])
        for s in args.wiki_slug:
            if s not in slugs:
                slugs.append(s)
        entry["ingested_into_slugs"] = slugs
        entry["ingested_at"] = utc_now_iso()
        save_manifest(MANIFEST_PATH, manifest)
        print(f"[SUCCESS] Marked {norm} as ingested ({', '.join(slugs) or 'no slug recorded'}).")
        return 0

    open_access_only = not args.allow_abstract_only

    if args.doi:
        if len(args.topic) != 1 or args.topic[0] not in topics_by_id:
            print("[ERROR] --doi requires exactly one valid --topic <id>.")
            return 1
        topic = topics_by_id[args.topic[0]]
        with RateLimitedClient() as http:
            epmc = EuropePMCClient(http)
            openalex = OpenAlexClient(http)
            crossref = CrossrefClient(http)
            rec = epmc.fetch_by_doi(args.doi)
            if not rec:
                print(f"[ERROR] DOI not found in Europe PMC: {args.doi}")
                return 1
            norm = normalize_doi(rec.get("doi") or args.doi)
            oa = openalex.enrich_dois([norm]).get(norm)
            cr = crossref.verify_doi(norm)
            accepted, score, study_type, reason = evaluate_candidate(
                rec, oa, cr, topic, open_access_only=open_access_only, allow_preprints=args.allow_preprints
            )
            if not accepted:
                print(f"[REJECTED] {norm} failed gate: {reason}")
                return 1
            if args.dry_run:
                print(f"[DRY-RUN] Accepted {norm} | score={score} | {study_type}")
                return 0
            pmcid = str(rec.get("pmcid") or "").strip()
            xml_text = epmc.fetch_fulltext_xml(pmcid) if pmcid else None
            if xml_text:
                sections = parse_jats_xml(xml_text)
                access_level = "full_text_oa"
            elif open_access_only:
                print(f"[ERROR] Strict OA mode: fullTextXML unavailable for {norm} ({pmcid}). Use --allow-abstract-only to override.")
                return 1
            else:
                sections = {"abstract": _clean_html_tags(str(rec.get("abstractText") or ""))}
                access_level = "abstract_only"

            title_clean = _clean_html_tags(str(rec.get("title") or "Untitled"))
            out_path = RAW_DIR / f"{slugify(str(rec.get('pubYear') or '0000') + '-' + title_clean)}.md"
            rendered = render_raw_markdown(rec, oa, study_type, score, sections, topic, access_level)
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            out_path.write_text(rendered, encoding="utf-8")
            upsert_manifest_entry(
                manifest,
                norm,
                {
                    "doi": norm,
                    "pmid": str(rec.get("pmid") or ""),
                    "pmcid": pmcid,
                    "title": title_clean,
                    "authors": _format_authors(rec),
                    "year": int(rec.get("pubYear") or 0) if str(rec.get("pubYear") or "").isdigit() else 0,
                    "journal": _extract_journal_title(rec),
                    "study_type": study_type,
                    "access_level": access_level,
                    "quality_score": score,
                    "raw_file": f"raw/{out_path.name}",
                    "sha256": compute_sha256(rendered),
                    "fetched_at": utc_now_iso(),
                },
                topic_id=topic["id"],
            )
            save_manifest(MANIFEST_PATH, manifest)
            print(f"[SUCCESS] Saved {norm} to raw/{out_path.name}")
        return 0

    selected_topics: list[dict[str, Any]] = []
    if args.topic:
        for tid in args.topic:
            if tid not in topics_by_id:
                print(f"[ERROR] Unknown topic ID: {tid}")
                return 1
            selected_topics.append(topics_by_id[tid])
    elif args.fill_gaps:
        catalog_text = CATALOG_PATH.read_text(encoding="utf-8") if CATALOG_PATH.exists() else ""
        counts = _compute_topic_counts(topics, manifest, catalog_text)
        gap_topics = [
            t
            for t in topics
            if counts[t["id"]]["raw_total"] < int(t.get("min_sources", 2))
            and (not args.priority or t.get("priority") == args.priority)
        ]
        gap_topics.sort(key=lambda t: (PRIORITY_ORDER.get(t.get("priority", "P2"), 9), counts[t["id"]]["raw_total"]))
        selected_topics = gap_topics[: max(1, args.max_topics)]
    else:
        parser.print_help()
        return 0

    if not selected_topics:
        print("[INFO] No uncovered topics matched the selection criteria.")
        return 0

    totals = {"saved": 0, "reused": 0, "skipped_no_xml": 0, "rejected": 0}
    failed_topics = 0
    with RateLimitedClient() as http:
        epmc = EuropePMCClient(http)
        openalex = OpenAlexClient(http)
        crossref = CrossrefClient(http)
        for topic in selected_topics:
            try:
                stats = harvest_topic(
                    topic,
                    epmc,
                    openalex,
                    crossref,
                    manifest,
                    RAW_DIR,
                    limit=args.limit,
                    open_access_only=open_access_only,
                    allow_preprints=args.allow_preprints,
                    dry_run=args.dry_run,
                )
            except (httpx.HTTPError, ValueError) as exc:
                failed_topics += 1
                logger.warning("Topic %s failed (%s); continuing remaining topics.", topic.get("id"), exc)
                continue
            for k in totals:
                totals[k] += stats[k]
            if not args.dry_run and stats["saved"] > 0:
                save_manifest(MANIFEST_PATH, manifest)

    if not args.dry_run:
        save_manifest(MANIFEST_PATH, manifest)

    print(
        f"\n[DONE] Topics={len(selected_topics)} | Failed={failed_topics} | Saved={totals['saved']} | "
        f"Reused={totals['reused']} | Skipped(no XML)={totals['skipped_no_xml']} | Rejected={totals['rejected']}"
    )
    if failed_topics == len(selected_topics) and totals["saved"] == 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
