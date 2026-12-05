"""Wiki Schema, Frontmatter, Link Integrity, and Coverage Validator.

Enforces Karpathy llm-wiki repository standards:
1. Validates YAML frontmatter across all category articles.
2. Checks that every article is cataloged in catalog.md (no orphans).
3. Checks that every entry in catalog.md exists on disk (no dead catalog entries).
4. Checks bidirectional graph connectivity across body links and related_pages.
5. Optionally audits topic and raw-source coverage against scripts/taxonomy.yaml.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

# Required Frontmatter Fields
REQUIRED_FIELDS = ["title", "diabetes_subtypes", "correlated_conditions", "sources"]

VALID_SUBTYPES = {
    "Type 1",
    "Type 2",
    "LADA",
    "MODY",
    "Gestational",
    "Type 3c",
    "Neonatal",
    "Secondary",
    "Prediabetes",
    "General",
}

VALID_SYSTEMS = {
    "Endocrine",
    "Cardiovascular",
    "Renal",
    "Nervous",
    "Immune",
    "Ocular",
    "Metabolic",
    "Hepatic",
    "Gastrointestinal",
    "Integumentary",
    "Musculoskeletal",
    "Reproductive",
    "Oral",
}

VALID_STUDY_TYPES = {
    "Systematic Review / Meta-Analysis",
    "Randomized Controlled Trial (RCT)",
    "Prospective Cohort Study",
    "Observational / Cross-Sectional",
    "Pathophysiology Review",
    "Clinical Consensus Statement",
}

TARGET_CATEGORIES = ["mechanisms", "subtypes", "comorbidities"]

_UNSAFE_HTML_RE = re.compile(
    r"</?(?:script|iframe|object|embed|svg|style|form|input|button|textarea|select|meta|link|base)\b",
    re.IGNORECASE,
)
_INLINE_EVENT_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
_UNSAFE_LINK_SCHEME_RE = re.compile(
    r"\]\(\s*(?:javascript|data|vbscript|http):",
    re.IGNORECASE,
)


def _strip_code_spans(markdown_body: str) -> str:
    """Remove fenced code blocks and inline code spans before security scanning."""
    out: list[str] = []
    in_fence = False
    for line in markdown_body.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append(re.sub(r"`[^`]+`", "", line))
    return "\n".join(out)


def extract_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter and markdown body."""
    pattern = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
    match = pattern.match(content)
    if not match:
        return {}, content
    try:
        data = yaml.safe_load(match.group(1)) or {}
        return data, match.group(2)
    except yaml.YAMLError as exc:
        print(f"  [ERROR] YAML parsing error: {exc}")
        return {}, content


def _normalize_slug(raw_slug: str) -> str:
    clean = raw_slug.split("#")[0].split("?")[0].strip()
    if not clean.startswith("/"):
        clean = f"/{clean}"
    if not clean.endswith("/"):
        clean = f"{clean}/"
    return clean


def validate_wiki_corpus(
    docs_dir: Path,
    catalog_path: Path,
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate frontmatter, catalog sync, internal links, and bidirectional graph."""
    errors: list[str] = []
    warnings: list[str] = []

    catalog_text = catalog_path.read_text(encoding="utf-8")
    slug_pattern = re.compile(r"/(?:subtypes|mechanisms|comorbidities)/[a-z0-9\-]+(?:/)?")
    catalog_slugs: set[str] = {
        s if s.endswith("/") else f"{s}/"
        for s in slug_pattern.findall(catalog_text)
    }

    article_files: list[Path] = []
    for cat in TARGET_CATEGORIES:
        cat_dir = docs_dir / cat
        if cat_dir.exists():
            article_files.extend(sorted(cat_dir.glob("*.md")))
            article_files.extend(sorted(cat_dir.glob("*.mdx")))

    disk_slugs: set[str] = set()
    all_known_paths: set[str] = set()
    for f in docs_dir.rglob("*.*"):
        if f.suffix in [".md", ".mdx"]:
            rel = f.relative_to(docs_dir).as_posix()
            slug_form = "/" + rel.rsplit(".", 1)[0] + "/"
            all_known_paths.add(slug_form)

    outgoing_links: dict[str, set[str]] = {}
    incoming_links: dict[str, set[str]] = {}
    link_pattern = re.compile(r"\[([^\]]+)\]\((/(?:subtypes|mechanisms|comorbidities)/[^\)]+)\)")

    for file_path in article_files:
        rel_path = file_path.relative_to(docs_dir).as_posix()
        if file_path.suffix.lower() == ".mdx":
            errors.append(
                f"{rel_path}: Pure .md policy violation — curated category articles must use .md (not .mdx)"
            )
        slug = "/" + rel_path.rsplit(".", 1)[0] + "/"
        disk_slugs.add(slug)
        outgoing_links.setdefault(slug, set())
        incoming_links.setdefault(slug, set())

        text = file_path.read_text(encoding="utf-8")
        fm, body = extract_frontmatter(text)

        scannable_body = _strip_code_spans(body)
        if _UNSAFE_HTML_RE.search(scannable_body) or _INLINE_EVENT_RE.search(scannable_body):
            errors.append(f"{rel_path}: Unsafe raw HTML or inline event handler detected in markdown body")
        if _UNSAFE_LINK_SCHEME_RE.search(scannable_body):
            errors.append(f"{rel_path}: Non-HTTPS or unsafe markdown link scheme detected in body")

        for field in REQUIRED_FIELDS:
            if field not in fm:
                errors.append(f"{rel_path}: Missing required frontmatter field '{field}'")

        subtypes = fm.get("diabetes_subtypes", [])
        if not isinstance(subtypes, list) or len(subtypes) == 0:
            errors.append(f"{rel_path}: 'diabetes_subtypes' must be a non-empty list")
        else:
            for st in subtypes:
                if st not in VALID_SUBTYPES:
                    errors.append(f"{rel_path}: Invalid diabetes_subtype '{st}'. Expected one of {sorted(VALID_SUBTYPES)}")

        systems = fm.get("affected_systems", [])
        if systems is not None:
            if not isinstance(systems, list):
                errors.append(f"{rel_path}: 'affected_systems' must be a list")
            else:
                for sys_name in systems:
                    if sys_name not in VALID_SYSTEMS:
                        errors.append(f"{rel_path}: Invalid affected_system '{sys_name}'. Expected one of {sorted(VALID_SYSTEMS)}")

        sources = fm.get("sources", [])
        if not isinstance(sources, list) or len(sources) == 0:
            errors.append(f"{rel_path}: 'sources' must contain at least 1 primary literature entry")
        else:
            for idx, s in enumerate(sources):
                if not isinstance(s, dict):
                    errors.append(f"{rel_path}: Source #{idx+1} is not a valid dictionary")
                    continue
                for s_key in ["title", "authors", "year", "study_type", "sample_or_scope", "url_or_doi"]:
                    if s_key not in s:
                        errors.append(f"{rel_path}: Source #{idx+1} missing key '{s_key}'")
                st_type = s.get("study_type")
                if st_type and st_type not in VALID_STUDY_TYPES:
                    errors.append(f"{rel_path}: Source #{idx+1} has invalid study_type '{st_type}'")
                raw_url = s.get("url_or_doi")
                if not isinstance(raw_url, str) or not raw_url.startswith("https://") or any(
                    ch.isspace() or ch in ('"', "'", "<", ">") for ch in raw_url
                ):
                    errors.append(f"{rel_path}: Source #{idx+1} url_or_doi must be a safe https:// URL")

        # Check internal links in markdown body
        for _, link_target in link_pattern.findall(body):
            clean_target = _normalize_slug(link_target)
            if clean_target not in all_known_paths:
                errors.append(f"{rel_path}: Broken internal link to '{link_target}'")
            elif clean_target != slug:
                outgoing_links[slug].add(clean_target)
                incoming_links.setdefault(clean_target, set()).add(slug)

        # Check frontmatter related_pages
        related_pages = fm.get("related_pages", [])
        if related_pages is not None:
            if not isinstance(related_pages, list):
                errors.append(f"{rel_path}: 'related_pages' must be a list")
            else:
                for rel_target in related_pages:
                    clean_rel = _normalize_slug(str(rel_target))
                    if clean_rel not in all_known_paths:
                        errors.append(f"{rel_path}: Broken related_pages target '{rel_target}'")
                    elif clean_rel != slug:
                        outgoing_links[slug].add(clean_rel)
                        incoming_links.setdefault(clean_rel, set()).add(slug)

        # Check optional plain_summary frontmatter block
        if "plain_summary" in fm and fm["plain_summary"] is not None:
            ps = fm["plain_summary"]
            if not isinstance(ps, dict):
                errors.append(f"{rel_path}: 'plain_summary' must be a mapping")
            else:
                overview = ps.get("overview")
                if not isinstance(overview, str) or not overview.strip():
                    errors.append(f"{rel_path}: 'plain_summary.overview' must be a non-empty string")
                elif _UNSAFE_HTML_RE.search(overview) or _INLINE_EVENT_RE.search(overview):
                    errors.append(f"{rel_path}: Unsafe HTML or inline event handler in 'plain_summary.overview'")

                takeaways = ps.get("key_takeaways")
                if not isinstance(takeaways, list) or not (1 <= len(takeaways) <= 6):
                    errors.append(f"{rel_path}: 'plain_summary.key_takeaways' must be a list of 1 to 6 strings")
                else:
                    for idx, item in enumerate(takeaways):
                        if not isinstance(item, str) or not item.strip():
                            errors.append(f"{rel_path}: 'plain_summary.key_takeaways[{idx}]' must be a non-empty string")
                        elif _UNSAFE_HTML_RE.search(item) or _INLINE_EVENT_RE.search(item):
                            errors.append(f"{rel_path}: Unsafe HTML or inline event handler in 'plain_summary.key_takeaways[{idx}]'")

                if "everyday_terms" in ps and ps["everyday_terms"] is not None:
                    terms = ps["everyday_terms"]
                    if not isinstance(terms, list):
                        errors.append(f"{rel_path}: 'plain_summary.everyday_terms' must be a list of strings")
                    else:
                        for idx, term in enumerate(terms):
                            if not isinstance(term, str) or not term.strip():
                                errors.append(f"{rel_path}: 'plain_summary.everyday_terms[{idx}]' must be a non-empty string")
                            elif _UNSAFE_HTML_RE.search(term) or _INLINE_EVENT_RE.search(term):
                                errors.append(f"{rel_path}: Unsafe HTML or inline event handler in 'plain_summary.everyday_terms[{idx}]'")

    # Catalog synchronization
    for orphan in sorted(disk_slugs - catalog_slugs):
        errors.append(f"Orphan file found (exists on disk but missing from catalog.md): {orphan}")

    for dead in sorted(catalog_slugs - disk_slugs):
        errors.append(f"Dead catalog link found (listed in catalog.md but missing on disk): {dead}")

    # Bidirectional graph connectivity checks
    if len(disk_slugs) > 1:
        for slug in sorted(disk_slugs):
            if len(incoming_links.get(slug, set())) == 0:
                warnings.append(f"Orphan graph node (0 incoming links from other articles): {slug}")
            for target in sorted(outgoing_links.get(slug, set())):
                if target in disk_slugs and slug not in outgoing_links.get(target, set()):
                    warnings.append(f"Asymmetric link: {slug} links to {target}, but {target} does not link back")

    meta = {
        "article_count": len(article_files),
        "disk_slugs": disk_slugs,
        "catalog_slugs": catalog_slugs,
        "incoming_links": incoming_links,
        "outgoing_links": outgoing_links,
    }
    return errors, warnings, meta


def compute_coverage_report(
    taxonomy_path: Path,
    manifest_path: Path,
    catalog_path: Path,
) -> dict[str, Any]:
    """Cross-reference taxonomy.yaml against raw/manifest.json and catalog.md."""
    taxonomy_data = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8")) or {}
    topics = taxonomy_data.get("topics", [])

    manifest_entries: dict[str, Any] = {}
    if manifest_path.exists():
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_entries = manifest_data.get("entries", {}) or {}

    catalog_text = catalog_path.read_text(encoding="utf-8") if catalog_path.exists() else ""

    by_category: dict[str, dict[str, int]] = {}
    by_priority: dict[str, dict[str, int]] = {}
    topic_rows: list[dict[str, Any]] = []

    for topic in topics:
        tid = topic["id"]
        cat = topic["category"]
        pri = topic.get("priority", "P2")
        min_src = int(topic.get("min_sources", 2))
        target_slugs = topic.get("target_wiki_slugs", [])

        raw_matches = [e for e in manifest_entries.values() if tid in (e.get("topic_ids") or [])]
        raw_count = len(raw_matches)
        pending_count = sum(1 for e in raw_matches if e.get("ingest_status") == "pending")
        published = any(slug in catalog_text for slug in target_slugs)
        raw_met = raw_count >= min_src

        cat_stats = by_category.setdefault(cat, {"total": 0, "raw_met": 0, "published": 0})
        cat_stats["total"] += 1
        cat_stats["raw_met"] += int(raw_met)
        cat_stats["published"] += int(published)

        pri_stats = by_priority.setdefault(pri, {"total": 0, "raw_met": 0, "published": 0})
        pri_stats["total"] += 1
        pri_stats["raw_met"] += int(raw_met)
        pri_stats["published"] += int(published)

        topic_rows.append(
            {
                "id": tid,
                "category": cat,
                "priority": pri,
                "raw_count": raw_count,
                "min_sources": min_src,
                "pending_count": pending_count,
                "published": published,
                "raw_met": raw_met,
            }
        )

    total_pending = sum(1 for e in manifest_entries.values() if e.get("ingest_status") == "pending")
    return {
        "total_topics": len(topics),
        "total_raw_entries": len(manifest_entries),
        "total_pending_ingest": total_pending,
        "by_category": by_category,
        "by_priority": by_priority,
        "topics": topic_rows,
    }


def print_coverage_report(report: dict[str, Any]) -> None:
    """Print human-readable coverage summary and next recommended commands."""
    print("\n==================================================")
    print(" Diabetes Literature Coverage Matrix Audit")
    print("==================================================")
    print(
        f"Total Topics: {report['total_topics']} | "
        f"Manifest Raw Entries: {report['total_raw_entries']} | "
        f"Pending INGEST: {report['total_pending_ingest']}"
    )

    print("\nBy Category:")
    for cat in ["subtypes", "mechanisms", "comorbidities"]:
        s = report["by_category"].get(cat, {"total": 0, "raw_met": 0, "published": 0})
        print(f"  - {cat:14s}: {s['published']:2d}/{s['total']:2d} published | {s['raw_met']:2d}/{s['total']:2d} meet raw quota")

    print("\nBy Priority:")
    for pri in ["P0", "P1", "P2"]:
        s = report["by_priority"].get(pri, {"total": 0, "raw_met": 0, "published": 0})
        print(f"  - {pri}: {s['published']:2d}/{s['total']:2d} published | {s['raw_met']:2d}/{s['total']:2d} meet raw quota")

    pri_rank = {"P0": 0, "P1": 1, "P2": 2}
    uncovered = [
        t for t in report["topics"] if not t["raw_met"]
    ]
    uncovered.sort(key=lambda t: (pri_rank.get(t["priority"], 9), t["raw_count"], t["id"]))

    if uncovered:
        print("\nTop Recommended Next Harvests:")
        for t in uncovered[:5]:
            print(
                f"  - [{t['priority']}] {t['id']} (raw: {t['raw_count']}/{t['min_sources']}, "
                f"wiki: {'yes' if t['published'] else 'no'}) -> "
                f"python scripts/fetch_sources.py --topic {t['id']} --limit {t['min_sources']}"
            )


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Validate wiki schema, link graph, and topic coverage.")
    parser.add_argument("--coverage", action="store_true", help="Print taxonomy and raw coverage gap report.")
    parser.add_argument("--strict-coverage", action="store_true", help="Exit 1 if any P0 topic lacks raw sources or published wiki coverage.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    docs_dir = repo_root / "frontend" / "src" / "content" / "docs"
    catalog_path = docs_dir / "catalog.md"
    taxonomy_path = repo_root / "scripts" / "taxonomy.yaml"
    manifest_path = repo_root / "raw" / "manifest.json"

    print("==================================================")
    print(" Running Diabetes Literature Wiki Validation")
    print(f" Target Docs Dir: {docs_dir}")
    print("==================================================")

    if not docs_dir.exists():
        print(f"[FATAL] Docs directory does not exist: {docs_dir}")
        return 1

    if not catalog_path.exists():
        print(f"[FATAL] catalog.md does not exist: {catalog_path}")
        return 1

    errors, warnings, meta = validate_wiki_corpus(docs_dir, catalog_path)
    print(f"\n[1/4] Scanned {meta['article_count']} curated articles for frontmatter schema.")
    print("[2/4] Verified catalog.md synchronization.")
    print("[3/4] Checked bidirectional graph connectivity (body links + related_pages).")
    print("[4/4] Finalized audit.")

    if warnings:
        print("\n--- WARNINGS ---")
        for w in warnings:
            print(f" [!] {w}")

    if args.coverage or args.strict_coverage:
        if not taxonomy_path.exists():
            errors.append(f"Taxonomy file missing for --coverage check: {taxonomy_path}")
        else:
            report = compute_coverage_report(taxonomy_path, manifest_path, catalog_path)
            print_coverage_report(report)
            if args.strict_coverage:
                p0_gaps = [
                    t["id"]
                    for t in report["topics"]
                    if t["priority"] == "P0" and (not t["raw_met"] or not t["published"])
                ]
                if p0_gaps:
                    errors.append(f"Strict coverage failed: P0 gaps remain for {', '.join(p0_gaps)}")

    if errors:
        print("\n--- VALIDATION ERRORS ---")
        for err in errors:
            print(f" [X] {err}")
        print(f"\nFailed with {len(errors)} error(s).")
        return 1

    print("\n[SUCCESS] All wiki pages passed schema validation, link integrity, and catalog synchronization!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
