# AGENTS.md — Local Curator Rulebook (Karpathy `llm-wiki` Pattern)

Welcome to the **Diabetes Literature Wiki & Read-Only AI Librarian**. This repository implements a hybrid Karpathy `llm-wiki` architecture: an open-access, machine-curated research archive maintained locally by LLM agents, compiled as a static Starlight documentation site, and surfaced to users via a read-only FastAPI librarian.

---

## 1. Ethical & Epistemic Guardrails (Non-Clinical Positioning)

1. **Informational & Educational Scope Only:**
   - This repository is an open-access, curated scientific literature archive on diabetes mellitus, its molecular and physiological mechanisms, systemic complications, and inter-disease relationships (comorbidities).
   - **NEVER** frame articles or synthesized responses as "medically reviewed," clinical directives, treatment recommendations, or personalized medical advice.
   - Disclaimers must be omnipresent: any user inquiring about personal diagnosis, symptom triage, or drug dosing must be referred to qualified healthcare providers.

2. **Strict Attribution & Contextualization:**
   - Always attribute empirical claims to specific published studies, clinical trials, systematic reviews, or pathophysiological consensus papers.
   - State the publication year, study design, and sample size or scope (e.g., *"In a 2024 multicenter prospective cohort study (n=1,420)..."*, *"In a 2021 meta-analysis of 14 RCTs (n=4,890)..."*).
   - When evidence is mixed or conflicting across trials, preserve both perspectives with their respective study designs and population characteristics; **never** discard or homogenize conflicting scientific data.

3. **Windows 10 & Technical Execution Constraints:**
   - **Encoding:** Always enforce `encoding="utf-8"` in all Python `open()`, `read_text()`, and `write_text()` operations to protect scientific glyphs (`β-cell`, `μmol/L`, `±SD`, `HbA1c ≥ 6.5%`).
   - **Paths:** Always use `pathlib.Path` with native Windows path handling in Python 3.11+. Do not hardcode POSIX forward-slash strings in OS-level scripts.
   - **PowerShell:** When running commands in Windows PowerShell, execute sequentially or separate with `;`. Do not use `&&` which is unsupported in PowerShell 5.1.

---

## 2. Repository Layout

```text
faq-diabetes/
├── AGENTS.md                        # This rulebook
├── PLAN.md                          # Implementation roadmap
├── .gitignore
├── .github/
│   ├── instructions/                # Persistent workspace & security memory instructions
│   └── workflows/                   # CI tests, SAST audit, source harvest, auto-ingest, Codeberg mirror
├── raw/                             # Immutable source papers, notes, study excerpts
│   ├── .gitkeep
│   └── manifest.json                # DOI-keyed ledger tracking raw files and ingest status
├── scripts/                         # Curator Python utilities
│   ├── taxonomy.yaml                # 36-topic diabetes coverage matrix & search queries
│   ├── fetch_sources.py             # Quality-gated Open Access harvester (Europe PMC + OpenAlex + Crossref)
│   ├── auto_ingest.py               # Automated raw/ -> pure .md synthesizer + catalog/log/corpus updater
│   ├── validate_wiki.py             # Schema validator, link integrity & --coverage checker
│   ├── ingest_helper.py             # Pre-ingestion formatter for manual extracts
│   └── tests/                       # Curator tests & shared cross-runtime safety vectors
├── backend/                         # Public read-only FastAPI Librarian service
│   ├── app/
│   │   ├── config.py                # Environment & directory configuration
│   │   ├── safety.py                # Regex safety & PII scrubbing guardrails
│   │   ├── librarian.py             # Two-step catalog retrieval engine (simple & research modes)
│   │   └── main.py                  # API routes & rate-limiting middleware
│   └── tests/                       # Safety & catalog integrity test suite
└── frontend/                        # Astro + Starlight static site & Cloudflare Worker
    ├── scripts/build-corpus.mjs     # Compiles catalog.md + articles into src/data/corpus.json
    └── src/
        ├── content.config.ts        # Zod schema for literature wiki collection
        ├── worker.ts                # Cloudflare Edge Worker (/api/ask, /api/health, static assets)
        ├── components/              # PlainSummaryCard, SourceCard, DisclaimerBanner, LibrarianChat, WikiMarkdownContent
        └── content/docs/
            ├── index.mdx            # Site landing page & overview
            ├── catalog.md           # Machine-readable master index (Karpathy index.md)
            ├── log.md               # Chronological curation audit log
            ├── mechanisms/          # Pathophysiological pathways
            ├── subtypes/            # Diabetes classifications & diagnostic boundaries
            └── comorbidities/       # Associated autoimmune, vascular & metabolic conditions
```

---

## 3. Frontmatter Schema Standard

Every page in `frontend/src/content/docs/{mechanisms,subtypes,comorbidities}/` MUST include YAML frontmatter matching this schema:

```yaml
---
title: "Article Title"
description: "A concise 1-2 sentence summary of the scientific focus."
date_added: "YYYY-MM-DD"
diabetes_subtypes:
  - "Type 1" # Valid: 'Type 1', 'Type 2', 'LADA', 'MODY', 'Gestational', 'Type 3c', 'Neonatal', 'Secondary', 'Prediabetes', 'General'
correlated_conditions:
  - "Hashimoto's Thyroiditis"
affected_systems:
  - "Endocrine" # Valid: 'Endocrine', 'Cardiovascular', 'Renal', 'Nervous', 'Immune', 'Ocular', 'Metabolic', 'Hepatic', 'Gastrointestinal', 'Integumentary', 'Musculoskeletal', 'Reproductive', 'Oral'
plain_summary: # Optional in schema; recommended for all curated articles
  overview: "2-3 plain-English sentences explaining the topic at roughly an 8th-grade reading level."
  key_takeaways:
    - "3-4 concise everyday takeaways grounded strictly in the cited studies."
  everyday_terms:
    - "everyday search phrase or lay symptom"
sources:
  - title: "Full paper or review title"
    authors: "Primary author et al."
    year: 2024
    study_type: "Systematic Review / Meta-Analysis" # Valid enum options below
    sample_or_scope: "n=1,420 adult patients"
    url_or_doi: "https://doi.org/10.xxxx/xxxxx"
related_pages:
  - "/subtypes/example-slug/"
---
```

### Valid `study_type` Enum Values:
- `Systematic Review / Meta-Analysis`
- `Randomized Controlled Trial (RCT)`
- `Prospective Cohort Study`
- `Observational / Cross-Sectional`
- `Pathophysiology Review`
- `Clinical Consensus Statement`

---

## 4. The Three Core Curator Operations

Local curators (and LLM agents working on maintainer tasks) must execute only these three structured operations (preceded by programmatic source harvesting into `raw/`):

### Pre-Ingestion Harvesting (`scripts/fetch_sources.py`)
1. **Check Coverage Gaps:** Run `python scripts/validate_wiki.py --coverage` to inspect uncovered topics in `scripts/taxonomy.yaml` and pending items in `raw/manifest.json`.
2. **Harvest Open Access Literature:** Run `python scripts/fetch_sources.py --fill-gaps` (or `--topic <id>`) to retrieve quality-gated, non-retracted, strict Open Access full-text papers from Europe PMC, OpenAlex, and Crossref into `raw/<slug>.md` and `raw/manifest.json` (`ingest_status: "pending"`).
3. **Mark Ingested:** After completing `OPERATION 1: INGEST` for a raw file, mark its DOI as ingested via `python scripts/fetch_sources.py --mark-ingested <doi> --wiki-slug /category/slug/`.

### OPERATION 1: `INGEST <raw_file>`
When adding a new paper or document from `raw/`:
1. **Read & Analyze:** Parse the raw source document in `raw/<filename>.md`. Extract the key study metadata (authors, year, design, cohort size, DOI), core pathophysiological mechanisms, and clinical observations.
2. **Determine Target Section:** Classify into one or more categories:
   - `mechanisms/` (e.g. molecular cascades, oxidative stress, signaling pathways, insulin resistance pathways)
   - `subtypes/` (e.g. LADA, MODY, T1D, T2D, neonatal diabetes)
   - `comorbidities/` (e.g. celiac disease, thyroiditis, retinopathy, cardiovascular disease, CKD)
3. **Draft / Update Wiki Articles:**
   - Create new pure `.md` files (never `.mdx` inside `subtypes/`, `mechanisms/`, or `comorbidities/`) or update existing `.md` files in `frontend/src/content/docs/`. `DisclaimerBanner` and `SourceCard` are injected automatically by `frontend/src/components/WikiMarkdownContent.astro`.
   - Maintain the required frontmatter with populated `sources` and `related_pages`.
   - Use standard bidirectional Markdown links (`[Article Name](/category/slug/)`) between interconnected concepts to form a dense knowledge graph.
4. **Update Master Catalog (`catalog.md`):**
   - Add or update the article entry in `frontend/src/content/docs/catalog.md`.
   - Include the Slug, Title, Subtypes, Correlated Conditions, Affected Systems, and a clean 1-sentence machine-readable summary.
5. **Update Operation Log (`log.md`):**
   - Append an entry formatted as:
     ```markdown
     ### [YYYY-MM-DD HH:MM] INGEST: <raw_filename>
     - **Files Created/Modified:** `category/slug.md`
     - **Key Topics:** Subtypes, mechanisms, or comorbidities added.
     - **Curator Notes:** Summary of additions.
     ```
6. **Update Manifest & Validate:** Mark the ingested DOI via `python scripts/fetch_sources.py --mark-ingested <doi> --wiki-slug /category/slug/` (when tracked in `raw/manifest.json`), then run `python scripts/validate_wiki.py` to ensure schema conformance and zero broken links.

---

### OPERATION 2: `LINT`
Periodic audit of repository health and scientific integrity:
1. **Run Automated Checker:** Execute `python scripts/validate_wiki.py --coverage` to verify schema conformance, link graph connectivity, and taxonomy coverage gaps.
2. **Orphan & Link Detection:**
   - Detect articles with no incoming links from other wiki pages.
   - Detect references to non-existent pages.
   - Detect discrepancy between files on disk and entries in `catalog.md`.
3. **Contradiction & Epistemic Audit:**
   - Review related articles to detect conflicting findings.
   - Ensure conflicting findings are contextualized with study design differences (e.g., differing cohort demographics, assay sensitivities) rather than synthesized into false consensus.
4. **Record in Log:**
   - Record lint findings and remediation actions in `frontend/src/content/docs/log.md`.

---

### OPERATION 3: `QUERY` (Local Exploration)
To synthesize answers for local research without altering the wiki:
1. **Catalog First:** Consult `frontend/src/content/docs/catalog.md` to identify candidate articles addressing the query.
2. **Read Pages:** Load only the identified pages with `encoding="utf-8"`.
3. **Synthesize:** Ground the answer entirely in the loaded documents. Explicitly cite the study design, cohort, year, and DOI.
4. **No Auto-Save:** Never alter or create wiki pages during a `QUERY` operation unless the maintainer specifically instructs an ingestion or revision.

---

## 5. Machine-Readable Catalog Format (`catalog.md`)

`catalog.md` serves as the deterministic index for Karpathy two-step routing. It must follow a structured table or parseable block layout:

```markdown
# Master Literature Catalog

| Slug | Title | Subtypes | Conditions | Systems | Summary |
|---|---|---|---|---|---|
| /subtypes/lada-pathophysiology/ | Latent Autoimmune Diabetes in Adults (LADA) Pathophysiology | LADA | Hashimoto's Thyroiditis, Celiac Disease | Endocrine, Immune | Characterized by adult-onset autoimmune beta-cell loss with positive GAD65 antibodies and slower C-peptide decline than juvenile T1D. |
```

This catalog allows the backend AI Librarian to route user queries with minimum context token usage and zero hallucinated URLs.

---

## 6. Engineering Robustness, Context7 MCP & Security Guardrails

1. **Mandatory Context7 MCP Documentation Lookup (`context7`):**
   - Whenever adding, upgrading, debugging, or modifying framework/library integrations—including **Astro**, **Starlight**, **Cloudflare Workers / Wrangler**, **FastAPI**, **Starlette**, **Pydantic**, or **httpx**—agents MUST query the **Context7 MCP server** (`resolve-library-id` followed by `query-docs`, scoped to a single concept per query) instead of relying on pre-training memory.
   - Never send API keys, credentials, or private user data inside Context7 query strings.

2. **Secret & Transport Hygiene:**
   - Pass upstream LLM credentials strictly via HTTP headers (`x-goog-api-key` for Gemini, `Authorization: Bearer` for OpenAI) using `SecretStr` in Python; **never** append API keys to request URLs (`?key=...`).
   - Keep `.env`, `.dev.vars`, and `.dev.vars.*` untracked (enforced in `.gitignore`). Never echo raw upstream exceptions, stack traces, or host filesystem paths in HTTP responses (`/api/health` or 5xx handlers).

3. **Pre-LLM Safety Parity & Prompt Isolation:**
   - Normalize incoming queries with Unicode `NFKC` and strip zero-width/invisible formatting and ASCII control characters before evaluating safety regexes.
   - Enforce emergency blocks for both unit-explicit (`mg/dL`, `mmol/L`) and unitless unambiguous glycemic crisis thresholds, prescriptive dosing refusals, and GDPR Article 9 PII redaction identically across `backend/app/safety.py` and `frontend/src/worker.ts`, verified against `scripts/tests/shared_safety_vectors.json`.
   - Separate LLM system instructions (`systemInstruction` / `role: "system"`) from untrusted user text wrapped in `<user_query>` tags, and enforce Cloudflare Turnstile `siteverify` (`action: "ask"`, `TURNSTILE_HOSTNAMES`) on non-emergency queries when configured.

4. **Path Containment, Pure `.md` Policy & Safe DOM Rendering:**
   - Keep curated category articles (`subtypes/`, `mechanisms/`, `comorbidities/`) as pure `.md` (enforced by `scripts/validate_wiki.py`), stripping raw HTML, ESM `import`/`export`, and non-`https://` links in `scripts/auto_ingest.py`.
   - Validate all LLM-selected slugs against `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$` and require membership in `catalog.md`. Enforce `Path.resolve().is_relative_to(docs_dir.resolve())` in Python and `Object.hasOwn(...)` in TypeScript.
   - Enforce `https://` URLs without credentials for all external citations (`url_or_doi`). Build interactive DOM output in `frontend/` using safe DOM APIs (`document.createElement` + `document.createTextNode`) with zero `innerHTML`.

5. **Supply Chain & CI Security:**
   - Parse untrusted external XML (e.g., Europe PMC JATS) exclusively with `defusedxml` under a 15 MB streaming ceiling and HTTPS-only redirect validation.
   - Maintain locked Python dependencies (`backend/requirements.lock`, `backend/requirements-dev.lock`) audited via `pip-audit`, pin Codeberg's SSH Ed25519 fingerprint in CI, and pin all GitHub Actions in `.github/workflows/` to full commit SHAs with least-privilege `permissions` and `timeout-minutes`.

---

## 7. Mandatory Repo Memory & `README.md` Maintenance

1. **Update Repo Memory on Every Notable Change:**
   - Whenever an AI agent ships a notable feature, fixes a non-trivial bug or CI failure, changes architecture/tooling, or discovers a repository-specific pitfall, it **MUST** update `.github/instructions/memory.instructions.md` (and `.github/instructions/security-memory.instructions.md` when security controls or CI/CD hardening rules are affected) in the same change set.
2. **Keep `README.md` Synchronized:**
   - Whenever changes may affect the repository layout, user-facing features, safety guardrails, API endpoints/contracts, CLI scripts, verification commands, or deployment workflows, the AI agent **MUST** review and update `README.md` in the same change set.
