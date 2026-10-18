"""Ingest Helper Utility for Diabetes Literature Archive.

Facilitates OPERATION 1 (INGEST) by converting external notes or text into
standardized raw/ Markdown extracts with metadata headers.
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path
import sys


RAW_TEMPLATE = """# RAW SOURCE EXTRACT: {title}

- **Ingestion Date:** {date}
- **Source Type:** {source_type}
- **Primary Citation:** {citation}
- **URL/DOI:** {doi}
- **Target Categories:** {categories}

---

## Abstract & Key Excerpts

{content}

---

## Key Mechanism & Comorbidity Notes

- **Subtypes Implicated:**
- **Physiological Cascades:**
- **Correlated Conditions:**
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Standardize source text into raw/ archive.")
    parser.add_argument("--title", required=True, help="Title of the paper or source study")
    parser.add_argument("--citation", default="Unspecified Authors et al.", help="Full citation or author list")
    parser.add_argument("--doi", default="", help="DOI or URL of the paper")
    parser.add_argument("--source-type", default="Peer-Reviewed Paper", help="RCT, Meta-Analysis, Review, etc.")
    parser.add_argument("--categories", default="mechanisms,subtypes", help="Target wiki categories")
    parser.add_argument("--input-file", help="Path to input plain text or markdown file")
    parser.add_argument("--slug", help="Filename slug (default derived from title)")

    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    raw_dir = repo_root / "raw"
    raw_dir.mkdir(exist_ok=True)

    if args.input_file:
        in_path = Path(args.input_file)
        if not in_path.exists():
            print(f"[ERROR] Input file not found: {in_path}")
            return 1
        content = in_path.read_text(encoding="utf-8")
    else:
        content = "(Paste raw excerpts, study methods, or extracted text here)"

    slug = args.slug
    if not slug:
        slug = args.title.lower()
        slug = "".join(c if c.isalnum() else "-" for c in slug)
        slug = "-".join(part for part in slug.split("-") if part)

    out_file = raw_dir / f"{slug}.md"
    today = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    rendered = RAW_TEMPLATE.format(
        title=args.title,
        date=today,
        source_type=args.source_type,
        citation=args.citation,
        doi=args.doi,
        categories=args.categories,
        content=content,
    )

    out_file.write_text(rendered, encoding="utf-8")
    print(f"[SUCCESS] Created raw extract at: {out_file}")
    print(f"Next step: Follow AGENTS.md OPERATION 1 to curate into frontend/src/content/docs/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
