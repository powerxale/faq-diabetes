"""Automated Literature Ingestion Curator (Karpathy OPERATION 1: INGEST).

Detects newly dropped or pending papers in raw/ (via raw/manifest.json and
directory scan), creates or enriches curated Starlight .mdx articles in
frontend/src/content/docs/, maintains bidirectional links, rebuilds
catalog.md, appends to log.md, marks DOIs ingested in raw/manifest.json,
and runs validate_wiki.py schema and graph integrity checks.

Supports Gemini 2.5 Flash synthesis (when GEMINI_API_KEY is present, passed
strictly via the x-goog-api-key header) with deterministic offline synthesis
as fallback or when --no-llm is specified.
"""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import re
import shutil
import subprocess  # nosec B404
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import yaml

try:
    from scripts import fetch_sources, validate_wiki
except ImportError:
    import fetch_sources
    import validate_wiki

logger = logging.getLogger("auto_ingest")

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = REPO_ROOT / "raw"
DEFAULT_MANIFEST_PATH = DEFAULT_RAW_DIR / "manifest.json"
DEFAULT_TAXONOMY_PATH = REPO_ROOT / "scripts" / "taxonomy.yaml"
DEFAULT_DOCS_DIR = REPO_ROOT / "frontend" / "src" / "content" / "docs"
DEFAULT_CATALOG_PATH = DEFAULT_DOCS_DIR / "catalog.md"
DEFAULT_LOG_PATH = DEFAULT_DOCS_DIR / "log.md"
DEFAULT_FRONTEND_DIR = REPO_ROOT / "frontend"

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-3.5-flash-lite:generateContent"
)
DEFAULT_FALLBACK_URL = "https://github.com/powerxale/faq-diabetes"
VALID_SLUG_RE = re.compile(r"^/(?:subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$")
CATEGORY_ORDER = ["subtypes", "mechanisms", "comorbidities"]


@dataclass
class RawDocument:
    """Parsed metadata and extracted text sections from a raw/*.md file."""

    path: Path
    rel_path: str
    title: str
    authors: str
    year: int
    study_type: str
    doi: str
    url_or_doi: str
    sample_or_scope: str
    topic_ids: list[str]
    target_category: str
    diabetes_subtypes: list[str]
    affected_systems: list[str]
    body: str
    sha256: str


@dataclass
class PendingItem:
    """A manifest entry paired with its parsed RawDocument and target wiki slug."""

    manifest_key: str
    manifest_entry: dict[str, Any]
    raw_doc: RawDocument
    target_slug: str
    topic: dict[str, Any] | None = None


@dataclass
class SynthesizedArticle:
    """Structured output used to render a curated Starlight .md file."""

    title: str
    description: str
    diabetes_subtypes: list[str]
    correlated_conditions: list[str]
    affected_systems: list[str]
    sources: list[dict[str, Any]]
    body_markdown: str
    summary: str
    key_concepts: str
    related_pages: list[str] = field(default_factory=list)
    plain_summary: dict[str, Any] | None = None


def _normalize_study_type(raw_type: Any) -> str:
    if isinstance(raw_type, str) and raw_type.strip() in validate_wiki.VALID_STUDY_TYPES:
        return raw_type.strip()
    lowered = str(raw_type or "").lower()
    if "systematic" in lowered or "meta-analysis" in lowered:
        return "Systematic Review / Meta-Analysis"
    if "randomized" in lowered or "rct" in lowered:
        return "Randomized Controlled Trial (RCT)"
    if "cohort" in lowered:
        return "Prospective Cohort Study"
    if "consensus" in lowered or "guideline" in lowered or "position statement" in lowered:
        return "Clinical Consensus Statement"
    if "observational" in lowered or "cross-sectional" in lowered:
        return "Observational / Cross-Sectional"
    return "Pathophysiology Review"


def _normalize_subtypes(raw_subtypes: Any) -> list[str]:
    if not isinstance(raw_subtypes, list):
        raw_subtypes = [raw_subtypes] if raw_subtypes else []
    cleaned = [s for s in raw_subtypes if isinstance(s, str) and s in validate_wiki.VALID_SUBTYPES]
    return list(dict.fromkeys(cleaned)) or ["General"]


def _normalize_systems(raw_systems: Any) -> list[str]:
    if not isinstance(raw_systems, list):
        raw_systems = [raw_systems] if raw_systems else []
    cleaned = [s for s in raw_systems if isinstance(s, str) and s in validate_wiki.VALID_SYSTEMS]
    return list(dict.fromkeys(cleaned)) or ["Endocrine", "Metabolic"]


def _safe_https_source_url(doi: str, url_or_doi: str | None) -> str:
    norm_doi = fetch_sources.normalize_doi(doi)
    if norm_doi:
        return f"https://doi.org/{norm_doi}"
    if isinstance(url_or_doi, str):
        trimmed = url_or_doi.strip()
        if trimmed.startswith("https://") and not any(
            ch.isspace() or ch in ('"', "'", "<", ">") for ch in trimmed
        ):
            return trimmed
    return DEFAULT_FALLBACK_URL


def parse_raw_file(raw_path: Path, raw_dir: Path) -> RawDocument:
    """Parse a raw/*.md paper or extract into a structured RawDocument."""
    text = raw_path.read_text(encoding="utf-8")
    fm, body = validate_wiki.extract_frontmatter(text)
    sha256 = fetch_sources.compute_sha256(text)

    heading_match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
    fallback_title = raw_path.stem.replace("-", " ").strip().title()
    raw_title = fm.get("title") or (heading_match.group(1).strip() if heading_match else fallback_title)
    title = re.sub(r"\s+", " ", str(raw_title)).strip()

    authors = str(fm.get("authors") or "Unspecified Authors et al.").strip()
    try:
        year = int(fm.get("year") or datetime.datetime.now(datetime.UTC).year)
    except (TypeError, ValueError):
        year = datetime.datetime.now(datetime.UTC).year

    study_type = _normalize_study_type(fm.get("study_type"))
    doi = fetch_sources.normalize_doi(str(fm.get("doi") or ""))
    url_or_doi = _safe_https_source_url(doi, fm.get("url_or_doi"))

    journal = str(fm.get("journal") or "").strip()
    pmcid = str(fm.get("pmcid") or "").strip()
    sample_or_scope = str(fm.get("sample_or_scope") or "").strip()
    if not sample_or_scope:
        parts = [p for p in [journal, pmcid, str(fm.get("access_level") or "")] if p]
        sample_or_scope = (
            f"Peer-reviewed publication ({', '.join(parts)})"
            if parts
            else "Curated literature source extract"
        )

    raw_topics = fm.get("topic_ids") or []
    topic_ids = [str(t).strip() for t in raw_topics if str(t).strip()] if isinstance(raw_topics, list) else []

    cat = str(fm.get("target_category") or "").strip().lower()
    if cat not in CATEGORY_ORDER:
        cat = "mechanisms"

    try:
        rel_path = f"raw/{raw_path.relative_to(raw_dir).as_posix()}"
    except ValueError:
        rel_path = f"raw/{raw_path.name}"

    return RawDocument(
        path=raw_path,
        rel_path=rel_path,
        title=title,
        authors=authors,
        year=year,
        study_type=study_type,
        doi=doi,
        url_or_doi=url_or_doi,
        sample_or_scope=sample_or_scope,
        topic_ids=topic_ids,
        target_category=cat,
        diabetes_subtypes=_normalize_subtypes(fm.get("diabetes_subtypes")),
        affected_systems=_normalize_systems(fm.get("affected_systems")),
        body=body.strip(),
        sha256=sha256,
    )


def _derive_target_slugs(
    raw_doc: RawDocument,
    entry: dict[str, Any],
    topic_map: dict[str, dict[str, Any]],
) -> list[tuple[str, dict[str, Any] | None]]:
    topic_ids = entry.get("topic_ids") or raw_doc.topic_ids
    matched: list[tuple[str, dict[str, Any] | None]] = []
    seen_slugs: set[str] = set()
    for tid in topic_ids:
        topic = topic_map.get(str(tid))
        if topic and topic.get("target_wiki_slugs"):
            slug = str(topic["target_wiki_slugs"][0])
            if VALID_SLUG_RE.match(slug) and slug not in seen_slugs:
                seen_slugs.add(slug)
                matched.append((slug, topic))
    if matched:
        return matched

    fm, _ = validate_wiki.extract_frontmatter(raw_doc.path.read_text(encoding="utf-8"))
    explicit_slug = str(fm.get("target_slug") or "").strip()
    if explicit_slug:
        normalized = explicit_slug if explicit_slug.endswith("/") else f"{explicit_slug}/"
        if not normalized.startswith("/"):
            normalized = f"/{normalized}"
        if VALID_SLUG_RE.match(normalized):
            return [(normalized, None)]

    cat = raw_doc.target_category
    if cat not in CATEGORY_ORDER:
        cat = "mechanisms"
    slug_name = fetch_sources.slugify(raw_doc.title or raw_doc.path.stem, max_len=60)
    return [(f"/{cat}/{slug_name}/", None)]


def _derive_target_slug(
    raw_doc: RawDocument,
    entry: dict[str, Any],
    topic_map: dict[str, dict[str, Any]],
) -> tuple[str, dict[str, Any] | None]:
    return _derive_target_slugs(raw_doc, entry, topic_map)[0]


def discover_pending_items(
    *,
    raw_dir: Path = DEFAULT_RAW_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH,
    slug_filter: str | None = None,
    persist_new_manifest_entries: bool = True,
) -> tuple[dict[str, Any], dict[str, list[PendingItem]]]:
    """Scan raw/ and raw/manifest.json for un-ingested papers grouped by target slug."""
    manifest = fetch_sources.load_manifest(manifest_path)
    entries: dict[str, Any] = manifest.setdefault("entries", {})

    topics = fetch_sources.load_taxonomy(taxonomy_path) if taxonomy_path.exists() else []
    topic_map = {str(t["id"]): t for t in topics if t.get("id")}

    tracked_paths: dict[str, str] = {}
    for key, entry in entries.items():
        rf = str(entry.get("raw_file") or "").strip()
        if rf:
            tracked_paths[rf.replace("\\", "/")] = key

    manifest_dirty = False
    if raw_dir.exists():
        for md_path in sorted(raw_dir.glob("*.md")):
            raw_doc = parse_raw_file(md_path, raw_dir)
            if raw_doc.rel_path in tracked_paths:
                continue
            manifest_key = raw_doc.doi if raw_doc.doi else f"manual:{md_path.stem}"
            if manifest_key in entries and entries[manifest_key].get("raw_file") == raw_doc.rel_path:
                continue
            fetch_sources.upsert_manifest_entry(
                manifest,
                manifest_key,
                {
                    "doi": raw_doc.doi,
                    "title": raw_doc.title,
                    "authors": raw_doc.authors,
                    "year": raw_doc.year,
                    "study_type": raw_doc.study_type,
                    "access_level": "manual_extract",
                    "raw_file": raw_doc.rel_path,
                    "sha256": raw_doc.sha256,
                    "fetched_at": fetch_sources.utc_now_iso(),
                },
                topic_id=raw_doc.topic_ids[0] if raw_doc.topic_ids else "",
            )
            if len(raw_doc.topic_ids) > 1:
                existing_tids = entries[manifest_key].setdefault("topic_ids", [])
                for extra_tid in raw_doc.topic_ids[1:]:
                    if extra_tid not in existing_tids:
                        existing_tids.append(extra_tid)
            tracked_paths[raw_doc.rel_path] = manifest_key
            manifest_dirty = True

    if manifest_dirty and persist_new_manifest_entries:
        fetch_sources.save_manifest(manifest_path, manifest)

    grouped: dict[str, list[PendingItem]] = {}
    normalized_filter = None
    if slug_filter:
        normalized_filter = slug_filter if slug_filter.endswith("/") else f"{slug_filter}/"
        if not normalized_filter.startswith("/"):
            normalized_filter = f"/{normalized_filter}"

    for key, entry in entries.items():
        is_ingested = entry.get("ingest_status") == "ingested"
        ingested_slugs = {str(s) for s in (entry.get("ingested_into_slugs") or [])}
        if is_ingested:
            has_uningested_topic = False
            for tid in entry.get("topic_ids") or []:
                topic_cfg = topic_map.get(str(tid))
                if topic_cfg and topic_cfg.get("target_wiki_slugs"):
                    candidate_slug = str(topic_cfg["target_wiki_slugs"][0])
                    if VALID_SLUG_RE.match(candidate_slug) and candidate_slug not in ingested_slugs:
                        has_uningested_topic = True
                        break
            if not has_uningested_topic:
                continue
        rel_file = str(entry.get("raw_file") or "").strip()
        if not rel_file:
            continue
        file_name = Path(rel_file).name
        raw_path = raw_dir / file_name
        if not raw_path.exists():
            logger.warning("Skipping manifest entry %s: raw file missing at %s", key, raw_path)
            continue
        raw_doc = parse_raw_file(raw_path, raw_dir)
        for target_slug, topic in _derive_target_slugs(raw_doc, entry, topic_map):
            if is_ingested and target_slug in ingested_slugs:
                continue
            if normalized_filter and target_slug != normalized_filter:
                continue
            grouped.setdefault(target_slug, []).append(
                PendingItem(
                    manifest_key=key,
                    manifest_entry=entry,
                    raw_doc=raw_doc,
                    target_slug=target_slug,
                    topic=topic,
                )
            )

    return manifest, grouped


def escape_mdx_angles(text: str) -> str:
    """Wrap bare '<digit' comparisons in LaTeX math outside code blocks and inline math."""
    lines = text.splitlines()
    out_lines: list[str] = []
    in_fence = False
    bare_lt_re = re.compile(r"(?<!\$)(?<![A-Za-z0-9_/])<\s*(\d+(?:\.\d+)?%?)")

    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence:
            out_lines.append(line)
            continue

        segments = re.split(r"(\$[^$]+\$|`[^`]+`)", line)
        rebuilt: list[str] = []
        for seg in segments:
            if (seg.startswith("$") and seg.endswith("$")) or (
                seg.startswith("`") and seg.endswith("`")
            ):
                rebuilt.append(seg)
            else:
                rebuilt.append(bare_lt_re.sub(r"$< \1$", seg))
        out_lines.append("".join(rebuilt))

    return "\n".join(out_lines)


def _strip_mdx_wrappers(body: str) -> str:
    cleaned = re.sub(r"^import\s+.*?;\s*\n?", "", body, flags=re.MULTILINE)
    cleaned = re.sub(r"<DisclaimerBanner\s*/>\s*\n?", "", cleaned)
    cleaned = re.sub(r"<SourceCard\b[^>]*/>\s*\n?", "", cleaned)
    return cleaned.strip()


_DANGEROUS_HTML_BLOCK_RE = re.compile(
    r"<(script|iframe|object|embed|svg|style|form)\b[^>]*>[\s\S]*?</\1\s*>",
    re.IGNORECASE,
)
_DANGEROUS_HTML_TAG_RE = re.compile(
    r"</?(?:script|iframe|object|embed|svg|style|form|input|button|textarea|select|meta|link|base)\b[^>]*>",
    re.IGNORECASE,
)
_INLINE_EVENT_HANDLER_RE = re.compile(r"\s+on[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.IGNORECASE)
_UNSAFE_MD_LINK_RE = re.compile(
    r"\[([^\]]+)\]\(\s*(?:javascript|data|vbscript|http):[^)]+\)",
    re.IGNORECASE,
)
_TOP_LEVEL_ESM_RE = re.compile(r"^\s*(?:import|export)\s+.*$", re.MULTILINE)


def _escape_prompt_delimiters(text: str) -> str:
    """Neutralize XML delimiter tags in untrusted raw source text before LLM prompting."""
    return re.sub(
        r"<(/?(?:source|raw_sources)\b[^>]*)>",
        r"&lt;\1&gt;",
        text,
        flags=re.IGNORECASE,
    )


def sanitize_markdown_body(body: str) -> str:
    """Strip unsafe HTML, inline event handlers, ESM statements, and non-HTTPS schemes outside code."""
    lines = body.splitlines()
    out_lines: list[str] = []
    in_fence = False

    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence:
            out_lines.append(line)
            continue

        segments = re.split(r"(`[^`]+`)", line)
        rebuilt: list[str] = []
        for seg in segments:
            if seg.startswith("`") and seg.endswith("`"):
                rebuilt.append(seg)
            else:
                cleaned = _TOP_LEVEL_ESM_RE.sub("", seg)
                cleaned = _DANGEROUS_HTML_BLOCK_RE.sub("", cleaned)
                cleaned = _DANGEROUS_HTML_TAG_RE.sub("", cleaned)
                cleaned = _INLINE_EVENT_HANDLER_RE.sub("", cleaned)
                cleaned = _UNSAFE_MD_LINK_RE.sub(r"\1", cleaned)
                rebuilt.append(cleaned)
        out_lines.append("".join(rebuilt))

    joined = "\n".join(out_lines)
    joined = _DANGEROUS_HTML_BLOCK_RE.sub("", joined)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


def _source_from_raw(doc: RawDocument, entry: dict[str, Any]) -> dict[str, Any]:
    doi = fetch_sources.normalize_doi(entry.get("doi") or doc.doi)
    url = _safe_https_source_url(doi, doc.url_or_doi)
    return {
        "title": str(entry.get("title") or doc.title).strip().rstrip("."),
        "authors": str(entry.get("authors") or doc.authors).strip(),
        "year": int(entry.get("year") or doc.year),
        "study_type": _normalize_study_type(entry.get("study_type") or doc.study_type),
        "sample_or_scope": doc.sample_or_scope,
        "url_or_doi": url,
    }


def _merge_sources(
    existing_sources: list[dict[str, Any]],
    new_sources: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    for src in [*existing_sources, *new_sources]:
        if not isinstance(src, dict):
            continue
        url = str(src.get("url_or_doi") or "").strip().lower()
        title_key = re.sub(r"\W+", "", str(src.get("title") or "").lower())
        if url and url != DEFAULT_FALLBACK_URL.lower() and url in seen_urls:
            continue
        if title_key and title_key in seen_titles:
            continue
        if url:
            seen_urls.add(url)
        if title_key:
            seen_titles.add(title_key)
        merged.append(
            {
                "title": str(src.get("title") or "Untitled Source").strip(),
                "authors": str(src.get("authors") or "Unspecified Authors et al.").strip(),
                "year": int(src.get("year") or datetime.datetime.now(datetime.UTC).year),
                "study_type": _normalize_study_type(src.get("study_type")),
                "sample_or_scope": str(src.get("sample_or_scope") or "Curated literature source").strip(),
                "url_or_doi": _safe_https_source_url("", src.get("url_or_doi")),
            }
        )
    return merged


def _extract_raw_highlights(raw_body: str, max_chars: int = 1600) -> str:
    """Extract concise, readable paragraphs from raw paper sections."""
    lines = [ln.strip() for ln in raw_body.splitlines()]
    collected: list[str] = []
    skip_sections = {"## curator notes", "## key table & figure captions", "### references"}
    skipping = False

    for line in lines:
        lower = line.lower()
        if lower in skip_sections:
            skipping = True
            continue
        if line.startswith("## ") and lower not in skip_sections:
            skipping = False
        if skipping or not line or line.startswith("# ") or "[...truncated" in line:
            continue
        if line.startswith("## "):
            collected.append(f"\n**{line[3:].strip()}:**")
        elif line.startswith("### "):
            continue
        else:
            collected.append(line)
        if sum(len(c) for c in collected) >= max_chars:
            break

    joined = "\n".join(collected).strip()
    if len(joined) > max_chars:
        joined = joined[:max_chars].rsplit(" ", 1)[0] + "..."
    return joined or "Full-text Open Access study extract ingested into the archive."


def _clean_plain_text(value: Any) -> str:
    """Strip unsafe HTML/event handlers and collapse whitespace for plain_summary strings."""
    cleaned = sanitize_markdown_body(str(value or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def _build_default_plain_summary(
    title: str,
    subtypes: list[str],
    conditions: list[str],
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    """Generate a deterministic, non-clinical plain_summary fallback block."""
    first_src = sources[0] if sources else {}
    src_year = first_src.get("year") or ""
    src_type = str(first_src.get("study_type") or "peer-reviewed research").lower()
    subtypes_label = ", ".join(subtypes) if subtypes else "diabetes"
    overview = (
        f"This article explains {title} in clear, everyday terms for informational purposes. "
        f"Drawing on {len(sources)} {src_type} source(s) (including {src_year} research), it covers how "
        f"{subtypes_label} affects the body and connects to related health conditions."
    )
    takeaways = [
        f"Explains the main biological mechanisms behind {title}.",
        f"Summarizes published research findings for {subtypes_label} without giving medical advice.",
        f"Highlights links with {', '.join(conditions[:3]) if conditions else 'related diabetes conditions'}.",
    ]
    terms = list(
        dict.fromkeys(
            [t.strip() for t in [title, *subtypes, *conditions[:4]] if isinstance(t, str) and t.strip()]
        )
    )[:8]
    return {
        "overview": overview,
        "key_takeaways": takeaways,
        "everyday_terms": terms,
    }


def _normalize_plain_summary(
    raw_ps: Any,
    fallback_ps: dict[str, Any],
) -> dict[str, Any]:
    """Validate and sanitize a plain_summary structure against schema requirements."""
    if not isinstance(raw_ps, dict):
        return fallback_ps

    overview = _clean_plain_text(raw_ps.get("overview"))
    if not overview:
        overview = str(fallback_ps.get("overview") or "").strip()

    raw_takeaways = raw_ps.get("key_takeaways")
    takeaways: list[str] = []
    if isinstance(raw_takeaways, list):
        for item in raw_takeaways:
            cleaned = _clean_plain_text(item)
            if cleaned and cleaned not in takeaways:
                takeaways.append(cleaned)
            if len(takeaways) >= 6:
                break
    if not takeaways:
        takeaways = list(fallback_ps.get("key_takeaways") or [])[:6]

    raw_terms = raw_ps.get("everyday_terms")
    terms: list[str] = []
    if isinstance(raw_terms, list):
        for term in raw_terms:
            cleaned = _clean_plain_text(term).replace("|", "/")
            if cleaned and cleaned not in terms:
                terms.append(cleaned)
            if len(terms) >= 8:
                break
    if not terms:
        terms = list(fallback_ps.get("everyday_terms") or [])[:8]

    return {
        "overview": overview,
        "key_takeaways": takeaways,
        "everyday_terms": terms,
    }


def synthesize_deterministic(
    slug: str,
    items: list[PendingItem],
    existing_fm: dict[str, Any] | None,
    existing_body: str | None,
) -> SynthesizedArticle:
    """Create or enrich an article deterministically without external LLM calls."""
    topic = next((it.topic for it in items if it.topic), None)
    new_sources = [_source_from_raw(it.raw_doc, it.manifest_entry) for it in items]
    existing_sources = list(existing_fm.get("sources") or []) if existing_fm else []
    merged_sources = _merge_sources(existing_sources, new_sources)

    if existing_fm:
        title = str(existing_fm.get("title") or items[0].raw_doc.title).strip()
        description = str(
            existing_fm.get("description")
            or f"Curated pathophysiological synthesis covering {title}."
        ).strip()
        subtypes = _normalize_subtypes(existing_fm.get("diabetes_subtypes"))
        systems = _normalize_systems(existing_fm.get("affected_systems"))
        conditions = list(dict.fromkeys(str(c) for c in (existing_fm.get("correlated_conditions") or [])))
    else:
        title = str(topic["title"]) if topic else items[0].raw_doc.title.rstrip(".")
        subtypes = _normalize_subtypes(
            topic["diabetes_subtypes"] if topic else items[0].raw_doc.diabetes_subtypes
        )
        systems = _normalize_systems(
            topic["affected_systems"] if topic else items[0].raw_doc.affected_systems
        )
        conditions = []
        for it in items:
            if it.topic and it.topic.get("title"):
                conditions.append(str(it.topic["title"]).split(":")[0])
        if not conditions:
            conditions = [f"{subtypes[0]} Diabetes"]
        description = (
            f"Curated open-access literature synthesis examining {title.lower()}, "
            f"empirical study cohorts, and contrasting pathophysiological mechanisms."
        )

    sections: list[str] = []
    if existing_body:
        sections.append(_strip_mdx_wrappers(existing_body))
        sections.append("## Newly Integrated Literature Evidence")
    else:
        sections.append(f"## Pathophysiological Overview\n\nThis archive entry synthesizes {len(items)} open-access publication(s) on **{title}**.")
        if topic and topic.get("contrasting_evidence_note"):
            sections.append(
                f"### Scope & Contrasting Evidence Focus\n\n{topic['contrasting_evidence_note']}"
            )
        sections.append("## Primary Literature Findings")

    for it in items:
        doc = it.raw_doc
        src = _source_from_raw(doc, it.manifest_entry)
        highlights = _extract_raw_highlights(doc.body, max_chars=1400)
        sections.append(
            f"### {src['title']} ({src['year']})\n\n"
            f"- **Attribution:** {src['authors']} ({src['year']}), *{src['study_type']}* — {src['sample_or_scope']} ([DOI / Source]({src['url_or_doi']})).\n\n"
            f"{highlights}"
        )

    body_markdown = escape_mdx_angles(sanitize_markdown_body("\n\n".join(sections)))
    first_src = merged_sources[0]
    summary = (
        f"Synthesizes {len(merged_sources)} primary source(s) on {title.lower()}, "
        f"anchored by {first_src['authors']} ({first_src['year']})."
    )
    key_concepts = f"{', '.join(subtypes)}; {', '.join(systems)} systems."
    fallback_ps = _build_default_plain_summary(title, subtypes, conditions or ["Diabetes Mellitus"], merged_sources)
    existing_ps = existing_fm.get("plain_summary") if existing_fm else None
    plain_summary = _normalize_plain_summary(existing_ps, fallback_ps) if existing_ps else fallback_ps

    return SynthesizedArticle(
        title=title,
        description=description,
        diabetes_subtypes=subtypes,
        correlated_conditions=conditions or ["Diabetes Mellitus"],
        affected_systems=systems,
        sources=merged_sources,
        body_markdown=body_markdown,
        summary=summary,
        key_concepts=key_concepts,
        plain_summary=plain_summary,
    )


def _strip_json_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```\s*$", "", cleaned)
    return cleaned.strip()


def _sanitize_internal_body_links(body: str, known_slugs: set[str], current_slug: str) -> str:
    link_re = re.compile(r"\[([^\]]+)\]\((/(?:subtypes|mechanisms|comorbidities)/[^)]+)\)")

    def _replace(match: re.Match[str]) -> str:
        label = match.group(1)
        target = validate_wiki._normalize_slug(match.group(2))
        if target in known_slugs and target != current_slug:
            return f"[{label}]({target})"
        return label

    return link_re.sub(_replace, body)


def synthesize_with_gemini(
    *,
    slug: str,
    items: list[PendingItem],
    existing_fm: dict[str, Any] | None,
    existing_body: str | None,
    known_slugs: set[str],
    api_key: str,
) -> SynthesizedArticle:
    """Synthesize or enrich an .mdx article via Gemini 2.5 Flash using x-goog-api-key."""
    topic = next((it.topic for it in items if it.topic), None)
    new_sources = [_source_from_raw(it.raw_doc, it.manifest_entry) for it in items]
    existing_sources = list(existing_fm.get("sources") or []) if existing_fm else []
    merged_sources = _merge_sources(existing_sources, new_sources)

    raw_blocks: list[str] = []
    for idx, it in enumerate(items, start=1):
        doc = it.raw_doc
        excerpt = _escape_prompt_delimiters(doc.body[:5500])
        safe_title = _escape_prompt_delimiters(doc.title)
        safe_scope = _escape_prompt_delimiters(doc.sample_or_scope)
        raw_blocks.append(
            f"<source index=\"{idx}\" doi=\"{doc.url_or_doi}\" year=\"{doc.year}\" "
            f"study_type=\"{doc.study_type}\" authors=\"{doc.authors}\">\n"
            f"Title: {safe_title}\n"
            f"Scope: {safe_scope}\n\n"
            f"{excerpt}\n"
            f"</source>"
        )

    existing_context = ""
    if existing_fm and existing_body:
        existing_context = (
            f"Existing article title: {existing_fm.get('title')}\n"
            f"Existing article body (preserve all prior citations and enrich with the new sources):\n"
            f"{_escape_prompt_delimiters(_strip_mdx_wrappers(existing_body)[:6000])}\n\n"
        )

    contrasting_note = (
        topic.get("contrasting_evidence_note", "") if topic else ""
    )
    system_instruction = (
        "You are a scientific literature curator for the Diabetes Literature Wiki (Karpathy llm-wiki).\n"
        "STRICT GUARDRAILS:\n"
        "1. Informational and educational scope ONLY. NEVER give clinical directives, drug dosing advice, "
        "treatment recommendations, or describe content as medically reviewed.\n"
        "2. Attribute every empirical claim explicitly to study author/year, study design, and cohort/sample size "
        "present in the provided <raw_sources>. Never invent numbers, cohorts, or citations.\n"
        "3. Preserve conflicting or mixed findings across studies with their methodological context.\n"
        "4. Write clean MDX markdown body WITHOUT YAML frontmatter, WITHOUT import statements, and WITHOUT "
        "<DisclaimerBanner /> or <SourceCard /> tags (the caller adds those).\n"
        "5. Wrap inequalities and math in LaTeX delimiters ($< 0.001$, $\\ge 6.5\\%$). Never write bare '<' before digits.\n"
        f"6. Allowed internal wiki links (only use exact slugs from this list): {sorted(known_slugs)}\n"
        "7. Include a plain_summary object written at roughly an 8th-grade reading level for everyday readers "
        "(non-clinical, grounded strictly in <raw_sources>): overview (2-3 plain-English sentences), "
        "key_takeaways (3-4 concise everyday bullet strings), everyday_terms (4-8 lay phrases or symptoms people search for).\n"
        "Respond strictly with valid JSON matching keys: "
        "title (str), description (str, 1-2 sentences), correlated_conditions (list[str]), "
        "summary (str, 1 sentence for catalog.md), key_concepts (str, comma-separated concepts), "
        "plain_summary (object with overview, key_takeaways, everyday_terms), body_markdown (str)."
    )

    user_prompt = (
        f"Target wiki slug: {slug}\n"
        f"Topic contrasting evidence note: {contrasting_note}\n\n"
        f"{existing_context}"
        f"<raw_sources>\n" + "\n\n".join(raw_blocks) + "\n</raw_sources>"
    )

    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    response = httpx.post(
        GEMINI_ENDPOINT,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        json=payload,
        timeout=60.0,
    )
    response.raise_for_status()
    data = response.json()
    text_out = data["candidates"][0]["content"]["parts"][0]["text"]
    parsed = json.loads(_strip_json_fences(text_out))

    fallback = synthesize_deterministic(slug, items, existing_fm, existing_body)
    title = str(parsed.get("title") or fallback.title).strip()
    description = str(parsed.get("description") or fallback.description).strip()
    raw_conds = parsed.get("correlated_conditions")
    conditions = (
        [str(c).strip() for c in raw_conds if str(c).strip()]
        if isinstance(raw_conds, list) and raw_conds
        else fallback.correlated_conditions
    )
    body_md = str(parsed.get("body_markdown") or fallback.body_markdown).strip()
    body_md = _strip_mdx_wrappers(body_md)
    body_md = sanitize_markdown_body(body_md)
    body_md = _sanitize_internal_body_links(body_md, known_slugs, slug)
    body_md = escape_mdx_angles(body_md)
    summary = str(parsed.get("summary") or fallback.summary).strip().replace("|", "/")
    key_concepts = str(parsed.get("key_concepts") or fallback.key_concepts).strip()
    plain_summary = _normalize_plain_summary(
        parsed.get("plain_summary"),
        fallback.plain_summary or _build_default_plain_summary(title, fallback.diabetes_subtypes, conditions, merged_sources),
    )

    return SynthesizedArticle(
        title=title,
        description=description,
        diabetes_subtypes=fallback.diabetes_subtypes,
        correlated_conditions=conditions,
        affected_systems=fallback.affected_systems,
        sources=merged_sources,
        body_markdown=body_md,
        summary=summary,
        key_concepts=key_concepts,
        plain_summary=plain_summary,
    )


def _slug_to_file_path(docs_dir: Path, slug: str) -> Path:
    clean = slug.strip("/")
    return docs_dir / f"{clean}.md"


def _load_existing_articles(docs_dir: Path) -> dict[str, tuple[Path, dict[str, Any], str]]:
    existing: dict[str, tuple[Path, dict[str, Any], str]] = {}
    for cat in CATEGORY_ORDER:
        cat_dir = docs_dir / cat
        if not cat_dir.exists():
            continue
        for file_path in sorted([*cat_dir.glob("*.md"), *cat_dir.glob("*.mdx")]):
            slug = f"/{cat}/{file_path.stem}/"
            fm, body = validate_wiki.extract_frontmatter(file_path.read_text(encoding="utf-8"))
            existing[slug] = (file_path, fm, body)
    return existing


def _select_related_pages(
    slug: str,
    subtypes: list[str],
    systems: list[str],
    existing_articles: dict[str, tuple[Path, dict[str, Any], str]],
    existing_related: list[str] | None = None,
) -> list[str]:
    selected: list[str] = []
    for rel in existing_related or []:
        norm = validate_wiki._normalize_slug(str(rel))
        if norm != slug and norm in existing_articles and norm not in selected:
            selected.append(norm)

    scored: list[tuple[int, str]] = []
    sub_set = set(subtypes)
    sys_set = set(systems)
    for other_slug, (_, other_fm, _) in existing_articles.items():
        if other_slug == slug or other_slug in selected:
            continue
        other_sub = set(other_fm.get("diabetes_subtypes") or [])
        other_sys = set(other_fm.get("affected_systems") or [])
        score = len(sub_set & other_sub) * 2 + len(sys_set & other_sys)
        scored.append((score, other_slug))

    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    for _, other_slug in scored:
        if len(selected) >= 3:
            break
        selected.append(other_slug)
    return selected


def _render_md_file(fm: dict[str, Any], body: str) -> str:
    ordered_fm: dict[str, Any] = {
        "title": fm["title"],
        "description": fm["description"],
        "date_added": fm["date_added"],
        "diabetes_subtypes": fm["diabetes_subtypes"],
        "correlated_conditions": fm["correlated_conditions"],
        "affected_systems": fm["affected_systems"],
    }
    if fm.get("plain_summary"):
        ordered_fm["plain_summary"] = fm["plain_summary"]
    ordered_fm["sources"] = fm["sources"]
    ordered_fm["related_pages"] = fm["related_pages"]
    fm_yaml = yaml.safe_dump(
        ordered_fm,
        sort_keys=False,
        allow_unicode=True,
        width=1000,
    ).strip()
    clean_body = sanitize_markdown_body(_strip_mdx_wrappers(body))
    return f"---\n{fm_yaml}\n---\n\n{clean_body}\n"


_render_mdx_file = _render_md_file


def _ensure_reciprocal_links(docs_dir: Path) -> None:
    """Guarantee every outgoing body/frontmatter link has a reciprocal related_pages entry."""
    articles = _load_existing_articles(docs_dir)
    if len(articles) <= 1:
        return

    link_pattern = re.compile(r"\[[^\]]+\]\((/(?:subtypes|mechanisms|comorbidities)/[^)]+)\)")
    outgoing: dict[str, set[str]] = {s: set() for s in articles}

    for slug, (_, fm, body) in articles.items():
        for target in link_pattern.findall(body):
            norm = validate_wiki._normalize_slug(target)
            if norm in articles and norm != slug:
                outgoing[slug].add(norm)
        for rel in fm.get("related_pages") or []:
            norm = validate_wiki._normalize_slug(str(rel))
            if norm in articles and norm != slug:
                outgoing[slug].add(norm)

    for slug, targets in outgoing.items():
        for target in targets:
            if slug not in outgoing[target]:
                target_path, target_fm, target_body = articles[target]
                rel_list = [
                    validate_wiki._normalize_slug(str(r))
                    for r in (target_fm.get("related_pages") or [])
                ]
                if slug not in rel_list:
                    rel_list.append(slug)
                target_fm["related_pages"] = rel_list
                target_path.write_text(_render_mdx_file(target_fm, target_body), encoding="utf-8")
                outgoing[target].add(slug)


def _parse_existing_catalog_metadata(catalog_path: Path) -> tuple[dict[str, str], dict[str, str]]:
    summaries: dict[str, str] = {}
    concepts: dict[str, str] = {}
    if not catalog_path.exists():
        return summaries, concepts

    text = catalog_path.read_text(encoding="utf-8")
    row_re = re.compile(r"^\|\s*(/(?:subtypes|mechanisms|comorbidities)/[a-z0-9-]+/)\s*\|([^|]*\|){4}\s*([^|]+)\s*\|$", re.MULTILINE)
    for match in row_re.finditer(text):
        summaries[match.group(1)] = match.group(3).strip()

    detail_blocks = re.split(r"^###\s+\d+\.\s+", text, flags=re.MULTILINE)
    for block in detail_blocks[1:]:
        slug_m = re.search(r"\*\*Slug:\*\*\s*`(/(?:subtypes|mechanisms|comorbidities)/[a-z0-9-]+/)`", block)
        concept_m = re.search(r"\*\*Key Concepts:\*\*\s*(.+)$", block, flags=re.MULTILINE)
        if slug_m and concept_m:
            concepts[slug_m.group(1)] = concept_m.group(1).strip()

    return summaries, concepts


def _format_source_citation_list(sources: list[dict[str, Any]]) -> str:
    citations: list[str] = []
    for src in sources:
        authors = str(src.get("authors") or "Authors").strip()
        surname = authors.split(",")[0].split(" ")[0].strip()
        year = src.get("year") or ""
        if "et al." in authors:
            citations.append(f"{surname} et al. ({year})")
        else:
            citations.append(f"{surname} ({year})")
    return ", ".join(citations) + "." if citations else "Curated archive sources."


def rebuild_catalog(
    docs_dir: Path,
    catalog_path: Path,
    overrides: dict[str, tuple[str, str]],
) -> None:
    """Deterministically rebuild catalog.md from all curated articles on disk."""
    existing_summaries, existing_concepts = _parse_existing_catalog_metadata(catalog_path)
    articles = _load_existing_articles(docs_dir)

    ordered_slugs: list[str] = []
    for cat in CATEGORY_ORDER:
        cat_slugs = sorted(s for s in articles if s.startswith(f"/{cat}/"))
        ordered_slugs.extend(cat_slugs)

    table_rows: list[str] = []
    detail_sections: list[str] = []

    for idx, slug in enumerate(ordered_slugs, start=1):
        _, fm, _ = articles[slug]
        title = str(fm.get("title") or slug).replace("|", "/")
        subtypes = [str(s) for s in (fm.get("diabetes_subtypes") or ["General"])]
        conditions = [str(c) for c in (fm.get("correlated_conditions") or ["Diabetes Mellitus"])]
        systems = [str(s) for s in (fm.get("affected_systems") or ["Endocrine"])]
        sources = list(fm.get("sources") or [])
        plain_summary = fm.get("plain_summary") if isinstance(fm.get("plain_summary"), dict) else {}
        everyday_terms = [
            str(t).strip() for t in (plain_summary.get("everyday_terms") or []) if str(t).strip()
        ]

        override_summary, override_concepts = overrides.get(slug, ("", ""))
        summary = (
            override_summary
            or existing_summaries.get(slug)
            or str(fm.get("description") or f"Curated synthesis on {title}.").replace("|", "/")
        ).strip()
        key_concepts = (
            override_concepts
            or existing_concepts.get(slug)
            or f"{', '.join(subtypes)}; {', '.join(systems)}."
        ).strip()

        table_rows.append(
            f"| {slug} | {title} | {', '.join(subtypes)} | {', '.join(conditions)} | {', '.join(systems)} | {summary} |"
        )
        detail_lines = [
            f"### {idx}. [{title}]({slug})",
            f"- **Slug:** `{slug}`",
            f"- **Subtypes:** {', '.join(f'`{s}`' for s in subtypes)}",
            f"- **Correlated Conditions:** {', '.join(f'`{c}`' for c in conditions)}",
            f"- **Affected Systems:** {', '.join(f'`{s}`' for s in systems)}",
            f"- **Key Concepts:** {key_concepts}",
        ]
        if everyday_terms:
            detail_lines.append(f"- **Everyday Search Terms:** {', '.join(everyday_terms)}")
        detail_lines.append(f"- **Sources Cited:** {_format_source_citation_list(sources)}")
        detail_sections.append("\n".join(detail_lines))

    catalog_md = (
        "---\n"
        'title: "Master Literature Catalog"\n'
        'description: "Deterministic master index of curated literature articles in the diabetes archive."\n'
        "---\n\n"
        "# Master Literature Catalog\n\n"
        "This catalog is the central machine-readable and human-navigable registry of all curated literature "
        "reviews and syntheses contained in this archive. It is utilized by local curation tools and the "
        "AI Librarian engine for deterministic routing.\n\n"
        "| Slug | Title | Subtypes | Conditions | Systems | Summary |\n"
        "|---|---|---|---|---|---|\n"
        + "\n".join(table_rows)
        + "\n\n---\n\n"
        "## Detailed Index Entries\n\n"
        + "\n\n".join(detail_sections)
        + "\n"
    )
    catalog_path.write_text(catalog_md, encoding="utf-8")


def append_log_entry(
    log_path: Path,
    *,
    created_files: list[str],
    updated_files: list[str],
    raw_files_ingested: list[str],
    synthesis_mode: str,
) -> None:
    """Append an OPERATION 1 INGEST audit entry to log.md."""
    timestamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M")
    if not log_path.exists():
        log_path.write_text(
            "---\n"
            'title: "Curation & Ingest Operation Log"\n'
            'description: "Chronological operational audit log tracking all ingest, lint, and repository modifications."\n'
            "---\n\n"
            "# Curation & Ingest Operation Log\n",
            encoding="utf-8",
        )

    existing = log_path.read_text(encoding="utf-8").rstrip()
    lines: list[str] = [
        existing,
        "",
        "---",
        "",
        f"### [{timestamp}] INGEST: Automated `raw/` Pipeline ({len(raw_files_ingested)} source(s))",
        f"- **Operation:** Automated `OPERATION 1: INGEST` ({synthesis_mode})",
        "- **Curator:** Automated Pipeline (`scripts/auto_ingest.py`)",
    ]
    if created_files:
        lines.append("- **Files Created:**")
        lines.extend(f"  - `{f}`" for f in created_files)
    if updated_files:
        lines.append("- **Files Modified:**")
        lines.extend(f"  - `{f}`" for f in updated_files)
    lines.append("- **Raw Sources Marked Ingested:**")
    lines.extend(f"  - `{rf}`" for rf in raw_files_ingested)
    lines.append("")

    log_path.write_text("\n".join(lines), encoding="utf-8")


def run_auto_ingest(
    *,
    raw_dir: Path = DEFAULT_RAW_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH,
    docs_dir: Path = DEFAULT_DOCS_DIR,
    catalog_path: Path = DEFAULT_CATALOG_PATH,
    log_path: Path = DEFAULT_LOG_PATH,
    use_llm: bool = True,
    dry_run: bool = False,
    slug_filter: str | None = None,
) -> dict[str, Any]:
    """Execute end-to-end automated ingestion for all pending raw/ papers."""
    manifest, grouped = discover_pending_items(
        raw_dir=raw_dir,
        manifest_path=manifest_path,
        taxonomy_path=taxonomy_path,
        slug_filter=slug_filter,
        persist_new_manifest_entries=not dry_run,
    )

    if not grouped:
        return {
            "pending_items": 0,
            "created": [],
            "updated": [],
            "ingested_raw_files": [],
            "synthesis_mode": "noop",
            "errors": [],
            "warnings": [],
        }

    if dry_run:
        return {
            "pending_items": sum(len(v) for v in grouped.values()),
            "target_slugs": sorted(grouped.keys()),
            "created": [],
            "updated": [],
            "ingested_raw_files": [],
            "synthesis_mode": "dry-run",
            "errors": [],
            "warnings": [],
        }

    api_key = os.environ.get("GEMINI_API_KEY", "").strip() if use_llm else ""
    existing_articles = _load_existing_articles(docs_dir)
    known_slugs = set(existing_articles.keys()) | set(grouped.keys())
    today_iso = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")

    created_files: list[str] = []
    updated_files: list[str] = []
    ingested_raw_files: list[str] = []
    catalog_overrides: dict[str, tuple[str, str]] = {}
    used_llm_count = 0

    for slug, items in sorted(grouped.items()):
        existing_tuple = existing_articles.get(slug)
        existing_fm = dict(existing_tuple[1]) if existing_tuple else None
        existing_body = existing_tuple[2] if existing_tuple else None

        synthesized: SynthesizedArticle | None = None
        if api_key:
            try:
                synthesized = synthesize_with_gemini(
                    slug=slug,
                    items=items,
                    existing_fm=existing_fm,
                    existing_body=existing_body,
                    known_slugs=known_slugs,
                    api_key=api_key,
                )
                used_llm_count += 1
            except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                logger.warning("Gemini synthesis failed for %s (%s); using deterministic fallback.", slug, exc)

        if synthesized is None:
            synthesized = synthesize_deterministic(slug, items, existing_fm, existing_body)

        related_pages = _select_related_pages(
            slug,
            synthesized.diabetes_subtypes,
            synthesized.affected_systems,
            existing_articles,
            existing_related=existing_fm.get("related_pages") if existing_fm else None,
        )

        target_path = _slug_to_file_path(docs_dir, slug)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        date_added = (
            str(existing_fm.get("date_added") or today_iso)
            if existing_fm
            else today_iso
        )
        fm_dict: dict[str, Any] = {
            "title": synthesized.title,
            "description": synthesized.description,
            "date_added": date_added,
            "diabetes_subtypes": synthesized.diabetes_subtypes,
            "correlated_conditions": synthesized.correlated_conditions,
            "affected_systems": synthesized.affected_systems,
            "sources": synthesized.sources,
            "related_pages": related_pages,
        }
        if synthesized.plain_summary:
            fm_dict["plain_summary"] = synthesized.plain_summary
        target_path.write_text(
            _render_mdx_file(fm_dict, synthesized.body_markdown),
            encoding="utf-8",
        )
        existing_articles[slug] = (target_path, fm_dict, synthesized.body_markdown)
        catalog_overrides[slug] = (synthesized.summary, synthesized.key_concepts)

        rel_doc_path = target_path.relative_to(docs_dir).as_posix()
        if existing_fm is not None:
            updated_files.append(rel_doc_path)
        else:
            created_files.append(rel_doc_path)

        for it in items:
            entry = manifest["entries"][it.manifest_key]
            entry["ingest_status"] = "ingested"
            slugs_list = entry.setdefault("ingested_into_slugs", [])
            if slug not in slugs_list:
                slugs_list.append(slug)
            if it.raw_doc.rel_path not in ingested_raw_files:
                ingested_raw_files.append(it.raw_doc.rel_path)

    _ensure_reciprocal_links(docs_dir)
    rebuild_catalog(docs_dir, catalog_path, catalog_overrides)

    synthesis_mode = (
        "gemini-3.5-flash-lite" if used_llm_count == len(grouped) else "deterministic-fallback"
    )
    if used_llm_count > 0 and used_llm_count < len(grouped):
        synthesis_mode = "hybrid-llm-and-deterministic"

    append_log_entry(
        log_path,
        created_files=created_files,
        updated_files=updated_files,
        raw_files_ingested=ingested_raw_files,
        synthesis_mode=synthesis_mode,
    )
    fetch_sources.save_manifest(manifest_path, manifest)

    errors, warnings, _ = validate_wiki.validate_wiki_corpus(docs_dir, catalog_path)
    return {
        "pending_items": sum(len(v) for v in grouped.values()),
        "created": created_files,
        "updated": updated_files,
        "ingested_raw_files": ingested_raw_files,
        "synthesis_mode": synthesis_mode,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(
        description="Automatically ingest new/pending raw/ papers into the Diabetes Wiki."
    )
    parser.add_argument("--dry-run", action="store_true", help="Inspect pending papers without modifying files.")
    parser.add_argument("--no-llm", action="store_true", help="Force deterministic offline synthesis.")
    parser.add_argument("--slug", default="", help="Restrict ingestion to a specific target slug (e.g. /subtypes/mody-monogenic-subtypes/).")
    parser.add_argument("--build-corpus", action="store_true", help="Rebuild frontend/src/data/corpus.json after ingestion.")
    args = parser.parse_args()

    result = run_auto_ingest(
        use_llm=not args.no_llm,
        dry_run=args.dry_run,
        slug_filter=args.slug or None,
    )

    if args.dry_run:
        print(f"[DRY-RUN] Pending raw entries: {result['pending_items']}")
        for slug in result.get("target_slugs", []):
            print(f"  - Target slug: {slug}")
        return 0

    if result["pending_items"] == 0:
        print("[INFO] No new or pending papers found in raw/. Nothing to ingest.")
        return 0

    print(
        f"[SUCCESS] Ingested {len(result['ingested_raw_files'])} raw source(s) "
        f"({len(result['created'])} created, {len(result['updated'])} updated) "
        f"using mode={result['synthesis_mode']}."
    )
    for err in result["errors"]:
        print(f"  [ERROR] {err}", file=sys.stderr)
    for warn in result["warnings"]:
        print(f"  [WARN] {warn}")

    if result["errors"]:
        return 1

    if args.build_corpus and DEFAULT_FRONTEND_DIR.exists():
        node_bin = shutil.which("node")
        if not node_bin:
            raise FileNotFoundError("node executable not found on PATH")
        subprocess.run(  # nosec B603
            [node_bin, "scripts/build-corpus.mjs"],
            cwd=str(DEFAULT_FRONTEND_DIR),
            check=True,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
