"""Ingest Helper Utility for Diabetes Literature Archive.

Facilitates OPERATION 1 (INGEST) by converting external notes or text into
standardized raw/ Markdown extracts with YAML frontmatter and registering them
in raw/manifest.json.
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path
import sys
from typing import List, Optional

import yaml

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from fetch_sources import (  # noqa: E402
    compute_sha256,
    load_manifest,
    normalize_doi,
    save_manifest,
    slugify,
    upsert_manifest_entry,
    utc_now_iso,
)


def render_manual_extract(
    *,
    title: str,
    citation: str,
    doi: str,
    source_type: str,
    categories: str,
    content: str,
    year: int,
    topic_id: str = "",
) -> str:
    """Render a manual raw extract with standardized YAML frontmatter."""
    norm_doi = normalize_doi(doi)
    url_or_doi = f"https://doi.org/{norm_doi}" if norm_doi else doi.strip()
    cat_list: List[str] = [c.strip() for c in categories.split(",") if c.strip()]
    primary_cat = cat_list[0] if cat_list else "mechanisms"

    frontmatter = {
        "title": title,
        "authors": citation,
        "year": year,
        "study_type": source_type,
        "doi": norm_doi,
        "url_or_doi": url_or_doi,
        "access_level": "manual_extract",
        "topic_ids": [topic_id] if topic_id else [],
        "target_category": primary_cat,
        "target_categories": cat_list,
        "fetched_at": utc_now_iso(),
    }
    fm_yaml = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()

    return (
        f"---\n{fm_yaml}\n---\n\n"
        f"# RAW SOURCE EXTRACT: {title}\n\n"
        f"## Abstract & Key Excerpts\n\n"
        f"{content.strip()}\n\n"
        f"---\n\n"
        f"## Key Mechanism & Comorbidity Notes\n\n"
        f"- **Subtypes Implicated:**\n"
        f"- **Physiological Cascades:**\n"
        f"- **Correlated Conditions:**\n"
    )


def create_raw_extract(
    *,
    title: str,
    citation: str = "Unspecified Authors et al.",
    doi: str = "",
    source_type: str = "Pathophysiology Review",
    categories: str = "mechanisms,subtypes",
    content: str = "(Paste raw excerpts, study methods, or extracted text here)",
    slug: Optional[str] = None,
    topic_id: str = "",
    year: Optional[int] = None,
    raw_dir: Optional[Path] = None,
    manifest_path: Optional[Path] = None,
) -> Path:
    """Write a standardized manual raw extract and register it in manifest.json."""
    repo_root = Path(__file__).resolve().parent.parent
    target_raw_dir = raw_dir or (repo_root / "raw")
    target_manifest = manifest_path or (target_raw_dir / "manifest.json")
    target_raw_dir.mkdir(parents=True, exist_ok=True)

    resolved_year = year if year is not None else datetime.datetime.now().year
    resolved_slug = slug or slugify(title)
    out_file = target_raw_dir / f"{resolved_slug}.md"

    rendered = render_manual_extract(
        title=title,
        citation=citation,
        doi=doi,
        source_type=source_type,
        categories=categories,
        content=content,
        year=resolved_year,
        topic_id=topic_id,
    )
    out_file.write_text(rendered, encoding="utf-8")

    norm_doi = normalize_doi(doi)
    manifest_key = norm_doi if norm_doi else f"manual:{resolved_slug}"
    manifest = load_manifest(target_manifest)
    upsert_manifest_entry(
        manifest,
        manifest_key,
        {
            "doi": norm_doi,
            "title": title,
            "authors": citation,
            "year": resolved_year,
            "study_type": source_type,
            "access_level": "manual_extract",
            "raw_file": f"raw/{out_file.name}",
            "sha256": compute_sha256(rendered),
            "fetched_at": utc_now_iso(),
        },
        topic_id=topic_id,
    )
    save_manifest(target_manifest, manifest)
    return out_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Standardize source text into raw/ archive.")
    parser.add_argument("--title", required=True, help="Title of the paper or source study")
    parser.add_argument("--citation", default="Unspecified Authors et al.", help="Full citation or author list")
    parser.add_argument("--doi", default="", help="DOI or URL of the paper")
    parser.add_argument("--source-type", default="Pathophysiology Review", help="Canonical study_type value")
    parser.add_argument("--categories", default="mechanisms,subtypes", help="Target wiki categories")
    parser.add_argument("--input-file", help="Path to input plain text or markdown file")
    parser.add_argument("--slug", help="Filename slug (default derived from title)")
    parser.add_argument("--topic-id", default="", help="Optional taxonomy topic ID from scripts/taxonomy.yaml")
    parser.add_argument("--year", type=int, help="Publication year (defaults to current year)")

    args = parser.parse_args()

    if args.input_file:
        in_path = Path(args.input_file)
        if not in_path.exists():
            print(f"[ERROR] Input file not found: {in_path}")
            return 1
        content = in_path.read_text(encoding="utf-8")
    else:
        content = "(Paste raw excerpts, study methods, or extracted text here)"

    out_file = create_raw_extract(
        title=args.title,
        citation=args.citation,
        doi=args.doi,
        source_type=args.source_type,
        categories=args.categories,
        content=content,
        slug=args.slug,
        topic_id=args.topic_id,
        year=args.year,
    )
    print(f"[SUCCESS] Created raw extract at: {out_file}")
    print("Next step: Follow AGENTS.md OPERATION 1 to curate into frontend/src/content/docs/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
