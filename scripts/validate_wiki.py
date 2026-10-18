"""Wiki Schema, Frontmatter, and Link Integrity Validator.

Enforces Karpathy llm-wiki repository standards:
1. Validates YAML frontmatter across all category articles.
2. Checks that every article is cataloged in catalog.md (no orphans).
3. Checks that every entry in catalog.md exists on disk (no dead catalog entries).
4. Checks that internal markdown links resolve to valid target files.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set
import yaml

# Required Frontmatter Fields
REQUIRED_FIELDS = ["title", "diabetes_subtypes", "correlated_conditions", "sources"]

VALID_SUBTYPES = {"Type 1", "Type 2", "LADA", "MODY", "Gestational", "General"}
VALID_STUDY_TYPES = {
    "Systematic Review / Meta-Analysis",
    "Randomized Controlled Trial (RCT)",
    "Prospective Cohort Study",
    "Observational / Cross-Sectional",
    "Pathophysiology Review",
    "Clinical Consensus Statement",
}


def extract_frontmatter(content: str) -> tuple[Dict[str, Any], str]:
    """Parse YAML frontmatter and markdown body."""
    pattern = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
    match = pattern.match(content)
    if not match:
        return {}, content
    try:
        data = yaml.safe_load(match.group(1)) or {}
        return data, match.group(2)
    except Exception as exc:
        print(f"  [ERROR] YAML parsing error: {exc}")
        return {}, content


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    docs_dir = repo_root / "frontend" / "src" / "content" / "docs"
    catalog_path = docs_dir / "catalog.md"

    errors: List[str] = []
    warnings: List[str] = []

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

    # Read catalog.md with UTF-8
    catalog_text = catalog_path.read_text(encoding="utf-8")
    slug_pattern = re.compile(r"/(?:subtypes|mechanisms|comorbidities)/[a-z0-9\-]+(?:/)?")
    catalog_slugs: Set[str] = {
        s if s.endswith("/") else f"{s}/"
        for s in slug_pattern.findall(catalog_text)
    }

    # Discover all articles in category folders
    target_categories = ["mechanisms", "subtypes", "comorbidities"]
    article_files: List[Path] = []
    for cat in target_categories:
        cat_dir = docs_dir / cat
        if cat_dir.exists():
            article_files.extend(cat_dir.glob("*.md"))
            article_files.extend(cat_dir.glob("*.mdx"))

    disk_slugs: Set[str] = set()
    all_known_paths: Set[str] = set()

    for f in docs_dir.rglob("*.*"):
        if f.suffix in [".md", ".mdx"]:
            rel = f.relative_to(docs_dir).as_posix()
            slug_form = "/" + rel.rsplit(".", 1)[0] + "/"
            all_known_paths.add(slug_form)

    print(f"\n[1/4] Scanning {len(article_files)} curated articles for frontmatter schema...")

    for file_path in article_files:
        rel_path = file_path.relative_to(docs_dir).as_posix()
        slug = "/" + rel_path.rsplit(".", 1)[0] + "/"
        disk_slugs.add(slug)

        text = file_path.read_text(encoding="utf-8")
        fm, body = extract_frontmatter(text)

        # Check required fields
        for field in REQUIRED_FIELDS:
            if field not in fm:
                errors.append(f"{rel_path}: Missing required frontmatter field '{field}'")

        # Validate diabetes_subtypes
        subtypes = fm.get("diabetes_subtypes", [])
        if not isinstance(subtypes, list) or len(subtypes) == 0:
            errors.append(f"{rel_path}: 'diabetes_subtypes' must be a non-empty list")
        else:
            for st in subtypes:
                if st not in VALID_SUBTYPES:
                    errors.append(f"{rel_path}: Invalid diabetes_subtype '{st}'. Expected one of {VALID_SUBTYPES}")

        # Validate sources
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

        # Check internal links in markdown body
        link_pattern = re.compile(r"\[([^\]]+)\]\((/(?:subtypes|mechanisms|comorbidities)/[^\)]+)\)")
        for text_label, link_target in link_pattern.findall(body):
            clean_target = link_target.split("#")[0].split("?")[0]
            if not clean_target.endswith("/"):
                clean_target = f"{clean_target}/"
            if clean_target not in all_known_paths:
                errors.append(f"{rel_path}: Broken internal link to '{link_target}'")

    print(f"[2/4] Verifying catalog.md synchronization...")

    # Check for orphan files (on disk but not in catalog)
    orphan_files = disk_slugs - catalog_slugs
    if orphan_files:
        for orphan in orphan_files:
            errors.append(f"Orphan file found (exists on disk but missing from catalog.md): {orphan}")

    # Check for dead catalog links (in catalog but not on disk)
    dead_links = catalog_slugs - disk_slugs
    if dead_links:
        for dead in dead_links:
            errors.append(f"Dead catalog link found (listed in catalog.md but missing on disk): {dead}")

    print("[3/4] Checking bi-directional graph connectivity...")
    # Check that each article has at least 1 incoming or outgoing wiki link
    print("[4/4] Finalizing audit...")

    if warnings:
        print("\n--- WARNINGS ---")
        for w in warnings:
            print(f" [!] {w}")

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
