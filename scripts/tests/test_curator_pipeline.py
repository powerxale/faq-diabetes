"""Offline unit tests for taxonomy, quality gate, JATS XML parsing, manifest, and validator."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import fetch_sources
import ingest_helper
import validate_wiki


def _make_sample_record(**overrides):
    base = {
        "doi": "10.2337/dc24-0001",
        "pmid": "39000001",
        "pmcid": "PMC11000001",
        "source": "MED",
        "inEPMC": "Y",
        "isOpenAccess": "Y",
        "title": "Systematic review and meta-analysis of diabetic kidney disease progression",
        "authorString": "Smith J, Doe A, Patel R, Lee K.",
        "pubYear": "2024",
        "journalTitle": "Diabetes Care",
        "citedByCount": 85,
        "abstractText": "Background: Diabetic kidney disease affects ~40% of diabetes patients.",
        "pubTypeList": {"pubType": ["Systematic Review", "Meta-Analysis"]},
        "meshHeadingList": {
            "meshHeading": [
                {"descriptorName": "Humans"},
                {"descriptorName": "Diabetic Nephropathies"},
            ]
        },
    }
    base.update(overrides)
    return base


def _make_sample_topic(**overrides):
    base = {
        "id": "diabetic-kidney-disease-nephropathy",
        "category": "comorbidities",
        "priority": "P0",
        "diabetes_subtypes": ["Type 1", "Type 2"],
        "affected_systems": ["Renal", "Cardiovascular"],
        "target_wiki_slugs": ["/comorbidities/diabetic-kidney-disease/"],
        "min_sources": 3,
        "allow_preclinical": False,
        "required_study_types": [
            "Clinical Consensus Statement",
            "Systematic Review / Meta-Analysis",
            "Pathophysiology Review",
        ],
        "queries": {
            "recent_synthesis": "diabetes",
            "landmark_or_mechanism": "diabetes mechanism",
        },
    }
    base.update(overrides)
    return base


def test_taxonomy_yaml_integrity():
    """scripts/taxonomy.yaml must define 36 valid topics aligned with wiki schema enums."""
    topics = fetch_sources.load_taxonomy(SCRIPTS_DIR / "taxonomy.yaml")
    assert len(topics) == 36

    seen_ids = set()
    docs_dir = REPO_ROOT / "frontend" / "src" / "content" / "docs"
    catalog_text = (docs_dir / "catalog.md").read_text(encoding="utf-8")

    for topic in topics:
        tid = topic["id"]
        assert tid not in seen_ids, f"Duplicate topic ID: {tid}"
        seen_ids.add(tid)

        assert topic["category"] in {"subtypes", "mechanisms", "comorbidities"}
        assert topic["priority"] in {"P0", "P1", "P2"}
        assert len(topic["diabetes_subtypes"]) >= 1
        assert set(topic["diabetes_subtypes"]).issubset(validate_wiki.VALID_SUBTYPES)
        assert len(topic["affected_systems"]) >= 1
        assert set(topic["affected_systems"]).issubset(validate_wiki.VALID_SYSTEMS)
        assert len(topic["required_study_types"]) >= 1
        assert set(topic["required_study_types"]).issubset(validate_wiki.VALID_STUDY_TYPES)

        queries = topic.get("queries", {})
        assert queries.get("recent_synthesis", "").strip()
        assert queries.get("landmark_or_mechanism", "").strip()

    # Existing 3 seed slugs must be represented in taxonomy target_wiki_slugs
    all_target_slugs = {s for t in topics for s in t.get("target_wiki_slugs", [])}
    for seed_slug in [
        "/subtypes/lada-pathophysiology/",
        "/comorbidities/autoimmune-thyroid-celiac-overlap/",
        "/mechanisms/glycemic-variability-endothelium/",
    ]:
        assert seed_slug in all_target_slugs
        assert seed_slug in catalog_text


def test_quality_gate_rejections_and_strict_oa():
    """Quality gate must reject retracted, missing DOI, case reports, preprints, animal-only, and non-OA."""
    topic = _make_sample_topic(allow_preclinical=False)

    # Missing DOI
    ok, _, _, reason = fetch_sources.evaluate_candidate(_make_sample_record(doi=""), None, None, topic)
    assert not ok and reason == "missing_doi"

    # Retracted via OpenAlex
    ok, _, _, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(), {"is_retracted": True, "cited_by_count": 10}, None, topic
    )
    assert not ok and reason == "retracted"

    # Retracted via Crossref update-to
    ok, _, _, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(), None, {"update-to": [{"type": "retraction"}]}, topic
    )
    assert not ok and reason == "retracted"

    # Case report excluded
    ok, _, _, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(pubTypeList={"pubType": ["Case Reports"]}), None, None, topic
    )
    assert not ok and reason.startswith("excluded_pub_type:")

    # Preprint excluded by default
    ok, _, _, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(source="PPR", pubTypeList={"pubType": ["Preprint"]}), None, None, topic
    )
    assert not ok and reason == "preprint_excluded"

    # Strict OA rejects non-OA or missing PMCID by default
    ok, _, _, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(isOpenAccess="N", pmcid=""), None, None, topic, open_access_only=True
    )
    assert not ok and reason == "not_open_access_fulltext"

    # Opt-in --allow-abstract-only accepts paywalled record with abstract
    ok, score, study_type, reason = fetch_sources.evaluate_candidate(
        _make_sample_record(isOpenAccess="N", pmcid=""), None, None, topic, open_access_only=False
    )
    assert ok and reason == "accepted" and score > 0 and study_type == "Systematic Review / Meta-Analysis"

    # Animal-only rejected when allow_preclinical=False, accepted when True
    animal_rec = _make_sample_record(
        meshHeadingList={"meshHeading": [{"descriptorName": "Animals"}, {"descriptorName": "Mice"}]}
    )
    ok, _, _, reason = fetch_sources.evaluate_candidate(animal_rec, None, None, topic)
    assert not ok and reason == "animal_only_preclinical"

    preclinical_topic = _make_sample_topic(allow_preclinical=True)
    ok, _, _, reason = fetch_sources.evaluate_candidate(animal_rec, None, None, preclinical_topic)
    assert ok and reason == "accepted"


def test_study_type_classification_and_scoring():
    """Study type classifier maps all 6 enums and scores tier-1 OA meta-analysis above observational."""
    topic = _make_sample_topic()

    cases = [
        (_make_sample_record(title="ADA Consensus Statement", pubTypeList={"pubType": ["Practice Guideline"]}), "Clinical Consensus Statement"),
        (_make_sample_record(title="Meta-analysis of DKD", pubTypeList={"pubType": ["Meta-Analysis"]}), "Systematic Review / Meta-Analysis"),
        (_make_sample_record(title="EMPA-REG OUTCOME randomized trial", pubTypeList={"pubType": ["Randomized Controlled Trial"]}), "Randomized Controlled Trial (RCT)"),
        (
            _make_sample_record(
                title="Prospective cohort study of C-peptide decline",
                pubTypeList={"pubType": ["Observational Study"]},
            ),
            "Prospective Cohort Study",
        ),
        (
            _make_sample_record(
                title="Cross-sectional prevalence of neuropathy",
                pubTypeList={"pubType": ["Observational Study"]},
            ),
            "Observational / Cross-Sectional",
        ),
        (
            _make_sample_record(title="Pathophysiology of endothelial injury", pubTypeList={"pubType": ["Review"]}),
            "Pathophysiology Review",
        ),
    ]
    for rec, expected in cases:
        assert fetch_sources.classify_study_type(rec) == expected

    ok1, score_meta, _, _ = fetch_sources.evaluate_candidate(
        _make_sample_record(journalTitle="Diabetes Care", citedByCount=250),
        {"cited_by_count": 300, "is_retracted": False},
        None,
        topic,
    )
    ok2, score_obs, _, _ = fetch_sources.evaluate_candidate(
        _make_sample_record(
            title="Cross-sectional evaluation",
            journalTitle="Unknown Local Bulletin",
            source="PMC",
            inEPMC="N",
            pubYear="2015",
            citedByCount=2,
            pubTypeList={"pubType": ["Observational Study"]},
        ),
        {"cited_by_count": 2, "is_retracted": False},
        None,
        topic,
    )
    assert ok1 and ok2
    assert score_meta > score_obs


def test_jats_xml_parser_utf8_and_truncation():
    """JATS XML parser preserves UTF-8 scientific symbols and enforces max_chars budget."""
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <article>
      <front>
        <article-meta>
          <abstract>
            <p>Pancreatic β-cell exhaustion with HbA1c ≥ 6.5% and creatinine 110 ± 12 μmol/L<xref ref-type="bibr" rid="b1">[1]</xref>.</p>
          </abstract>
        </article-meta>
      </front>
      <body>
        <sec sec-type="methods">
          <title>Methods</title>
          <p>Prospective cohort (n=1,200) evaluated over 5 years.</p>
        </sec>
        <sec sec-type="results">
          <title>Results</title>
          <p>Hazard ratio 0.68 (95% CI 0.54–0.85; p &lt; 0.001).</p>
        </sec>
        <sec sec-type="discussion">
          <title>Discussion and Limitations</title>
          <p>Residual confounding cannot be excluded in observational subgroups.</p>
        </sec>
      </body>
      <back>
        <table-wrap id="T1">
          <label>Table 1</label>
          <caption><p>Baseline characteristics including eGFR and UACR.</p></caption>
        </table-wrap>
      </back>
    </article>
    """
    sections = fetch_sources.parse_jats_xml(sample_xml, max_chars=28000)
    assert "β-cell" in sections["abstract"]
    assert "HbA1c ≥ 6.5%" in sections["abstract"]
    assert "μmol/L" in sections["abstract"]
    assert "n=1,200" in sections["methods"]
    assert "Hazard ratio 0.68" in sections["results"]
    assert "Residual confounding" in sections["discussion"]
    assert "**Table 1:** Baseline characteristics" in sections["tables"]

    # Truncation test
    long_p = "Glucose variability induces mitochondrial superoxide overproduction. " * 400
    long_xml = f"<article><body><sec sec-type='results'><title>Results</title><p>{long_p}</p></sec></body></article>"
    truncated = fetch_sources.parse_jats_xml(long_xml, max_chars=1500)
    assert len(truncated["results"]) <= 1600
    assert "truncated to curator context budget" in truncated["results"]


def test_manifest_deduplication_and_mark_ingested(tmp_path: Path):
    """Harvesting an existing DOI merges topic_ids without overwriting immutable raw files."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    manifest_path = raw_dir / "manifest.json"

    existing_file = raw_dir / "2024-existing-paper.md"
    existing_file.write_text("IMMUTABLE RAW CONTENT", encoding="utf-8")

    manifest = fetch_sources.load_manifest(manifest_path)
    fetch_sources.upsert_manifest_entry(
        manifest,
        "10.2337/dc24-0001",
        {
            "doi": "10.2337/dc24-0001",
            "raw_file": "raw/2024-existing-paper.md",
            "sha256": fetch_sources.compute_sha256("IMMUTABLE RAW CONTENT"),
        },
        topic_id="topic-a",
    )
    fetch_sources.save_manifest(manifest_path, manifest)

    # Mock API clients returning the same DOI for topic-b
    epmc = MagicMock()
    epmc.search.return_value = [_make_sample_record(doi="https://doi.org/10.2337/DC24-0001")]
    openalex = MagicMock()
    openalex.enrich_dois.return_value = {"10.2337/dc24-0001": {"cited_by_count": 50, "is_retracted": False}}
    crossref = MagicMock()
    crossref.verify_doi.return_value = None

    manifest_loaded = fetch_sources.load_manifest(manifest_path)
    stats = fetch_sources.harvest_topic(
        _make_sample_topic(id="topic-b"),
        epmc,
        openalex,
        crossref,
        manifest_loaded,
        raw_dir,
        limit=2,
        dry_run=False,
    )
    fetch_sources.save_manifest(manifest_path, manifest_loaded)

    assert stats["reused"] == 1
    assert stats["saved"] == 0
    assert existing_file.read_text(encoding="utf-8") == "IMMUTABLE RAW CONTENT"
    assert manifest_loaded["entries"]["10.2337/dc24-0001"]["topic_ids"] == ["topic-a", "topic-b"]
    assert manifest_loaded["entries"]["10.2337/dc24-0001"]["ingest_status"] == "pending"


def test_ingest_helper_writes_frontmatter_and_manifest(tmp_path: Path):
    """ingest_helper.create_raw_extract emits YAML frontmatter and updates manifest.json."""
    raw_dir = tmp_path / "raw"
    manifest_path = raw_dir / "manifest.json"

    out_path = ingest_helper.create_raw_extract(
        title="UKPDS 30-Year Follow-Up Legacy Effect",
        citation="Holman RR et al.",
        doi="https://doi.org/10.1056/NEJMoa0806470",
        source_type="Randomized Controlled Trial (RCT)",
        categories="comorbidities,mechanisms",
        content="Intensive glucose control produced sustained β-cell and microvascular benefits.",
        topic_id="cardiovascular-atherosclerosis-cad-pad",
        year=2008,
        raw_dir=raw_dir,
        manifest_path=manifest_path,
    )

    assert out_path.exists()
    raw_text = out_path.read_text(encoding="utf-8")
    assert "β-cell" in raw_text
    assert raw_text.startswith("---\n")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = manifest["entries"]["10.1056/nejmoa0806470"]
    assert entry["ingest_status"] == "pending"
    assert entry["access_level"] == "manual_extract"
    assert entry["topic_ids"] == ["cardiovascular-atherosclerosis-cad-pad"]


def test_validate_wiki_bidirectional_and_coverage(tmp_path: Path):
    """validate_wiki detects broken related_pages, orphan warnings, and coverage gaps."""
    docs = tmp_path / "docs"
    (docs / "subtypes").mkdir(parents=True)
    (docs / "mechanisms").mkdir(parents=True)
    (docs / "comorbidities").mkdir(parents=True)

    (docs / "subtypes" / "alpha.md").write_text(
        """---
title: "Alpha"
diabetes_subtypes: ["Type 1"]
correlated_conditions: ["None"]
affected_systems: ["Endocrine"]
sources:
  - title: "Paper"
    authors: "Author A"
    year: 2024
    study_type: "Pathophysiology Review"
    sample_or_scope: "Review"
    url_or_doi: "https://doi.org/10.1000/a"
related_pages:
  - "/mechanisms/missing-page/"
---
Body text linking to [Beta](/mechanisms/beta/).
""",
        encoding="utf-8",
    )
    (docs / "mechanisms" / "beta.md").write_text(
        """---
title: "Beta"
diabetes_subtypes: ["Type 2"]
correlated_conditions: ["None"]
affected_systems: ["Metabolic"]
sources:
  - title: "Paper B"
    authors: "Author B"
    year: 2024
    study_type: "Pathophysiology Review"
    sample_or_scope: "Review"
    url_or_doi: "https://doi.org/10.1000/b"
---
No backlink to alpha.
""",
        encoding="utf-8",
    )
    catalog_path = docs / "catalog.md"
    catalog_path.write_text(
        "| /subtypes/alpha/ | Alpha |\n| /mechanisms/beta/ | Beta |\n",
        encoding="utf-8",
    )

    errors, warnings, _ = validate_wiki.validate_wiki_corpus(docs, catalog_path)
    assert any("Broken related_pages target '/mechanisms/missing-page/'" in e for e in errors)
    assert any("Orphan graph node" in w and "/subtypes/alpha/" in w for w in warnings)
    assert any("Asymmetric link" in w for w in warnings)

    # Coverage report fixture
    tax_path = tmp_path / "taxonomy.yaml"
    tax_path.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "topics": [
                    {
                        "id": "topic-1",
                        "category": "subtypes",
                        "priority": "P0",
                        "min_sources": 2,
                        "target_wiki_slugs": ["/subtypes/alpha/"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "entries": {
                    "10.1000/1": {"topic_ids": ["topic-1"], "ingest_status": "pending"},
                },
            }
        ),
        encoding="utf-8",
    )
    report = validate_wiki.compute_coverage_report(tax_path, manifest_path, catalog_path)
    assert report["total_topics"] == 1
    assert report["total_pending_ingest"] == 1
    assert report["by_category"]["subtypes"]["published"] == 1
    assert report["by_category"]["subtypes"]["raw_met"] == 0


def test_parse_jats_xml_blocks_entity_expansion_and_oversize():
    """parse_jats_xml must reject XML entity expansion (Billion Laughs) and oversized inputs."""
    import pytest
    from defusedxml import EntitiesForbidden

    malicious_xml = """<?xml version="1.0"?>
<!DOCTYPE lolz [
  <!ENTITY lol "lol">
  <!ENTITY lol2 "&lol;&lol;&lol;&lol;">
]>
<article><body><p>&lol2;</p></body></article>"""
    with pytest.raises(EntitiesForbidden):
        fetch_sources.parse_jats_xml(malicious_xml)

    oversized = "<article/>" + (" " * (fetch_sources.MAX_XML_BYTES + 10))
    with pytest.raises(ValueError, match="15 MB"):
        fetch_sources.parse_jats_xml(oversized)


def test_validate_wiki_rejects_non_https_source_urls(tmp_path):
    """validate_wiki_corpus must reject javascript: or http:// url_or_doi values."""
    docs = tmp_path / "docs"
    (docs / "subtypes").mkdir(parents=True)
    (docs / "subtypes" / "xss.md").write_text(
        """---
title: "XSS Test"
diabetes_subtypes: ["Type 1"]
correlated_conditions: ["None"]
sources:
  - title: "Bad Source"
    authors: "Attacker"
    year: 2024
    study_type: "Pathophysiology Review"
    sample_or_scope: "Test"
    url_or_doi: "javascript:alert(1)"
---
Body.
""",
        encoding="utf-8",
    )
    catalog_path = docs / "catalog.md"
    catalog_path.write_text("| /subtypes/xss/ | XSS Test |\n", encoding="utf-8")

    errors, _, _ = validate_wiki.validate_wiki_corpus(docs, catalog_path)
    assert any("must be a safe https:// URL" in e for e in errors)


def test_validate_wiki_rejects_mdx_and_unsafe_body_html(tmp_path):
    """validate_wiki_corpus rejects .mdx files in category folders, raw HTML, and unsafe body links."""
    docs = tmp_path / "docs"
    (docs / "subtypes").mkdir(parents=True)
    (docs / "subtypes" / "bad.mdx").write_text(
        """---
title: "Bad MDX"
diabetes_subtypes: ["Type 1"]
correlated_conditions: ["None"]
sources:
  - title: "Paper"
    authors: "Author"
    year: 2024
    study_type: "Pathophysiology Review"
    sample_or_scope: "Test"
    url_or_doi: "https://doi.org/10.1000/a"
---
<script>alert(1)</script>
[click](javascript:alert(1))
""",
        encoding="utf-8",
    )
    catalog_path = docs / "catalog.md"
    catalog_path.write_text("| /subtypes/bad/ | Bad MDX |\n", encoding="utf-8")

    errors, _, _ = validate_wiki.validate_wiki_corpus(docs, catalog_path)
    assert any("Pure .md policy violation" in e for e in errors)
    assert any("Unsafe raw HTML" in e for e in errors)
    assert any("Non-HTTPS or unsafe markdown link scheme" in e for e in errors)


def test_fetch_sources_main_continues_after_topic_timeout(monkeypatch, tmp_path):
    """main() must continue harvesting remaining topics and save manifest if one topic times out."""
    import httpx

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    manifest_path = raw_dir / "manifest.json"
    manifest_path.write_text('{"entries": {}}', encoding="utf-8")

    t1 = _make_sample_topic(id="topic-one")
    t2 = _make_sample_topic(id="topic-two")
    monkeypatch.setattr(fetch_sources, "RAW_DIR", raw_dir)
    monkeypatch.setattr(fetch_sources, "MANIFEST_PATH", manifest_path)
    monkeypatch.setattr(fetch_sources, "load_taxonomy", lambda _: [t1, t2])

    calls: list[str] = []

    def fake_harvest(topic, *_args, **_kwargs):
        calls.append(topic["id"])
        if topic["id"] == "topic-one":
            raise httpx.ReadTimeout("timed out")
        return {"saved": 2, "reused": 0, "skipped_no_xml": 0, "rejected": 0}

    saved_manifests: list[dict] = []
    monkeypatch.setattr(fetch_sources, "harvest_topic", fake_harvest)
    monkeypatch.setattr(fetch_sources, "save_manifest", lambda _p, m: saved_manifests.append(dict(m)))
    monkeypatch.setattr(sys, "argv", ["fetch_sources.py", "--topic", "topic-one", "--topic", "topic-two"])

    rc = fetch_sources.main()
    assert rc == 0
    assert calls == ["topic-one", "topic-two"]
    assert len(saved_manifests) >= 1

