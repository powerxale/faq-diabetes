# PLAN.md — Diabetes Literature Wiki & Read-Only AI Librarian (Karpathy `llm-wiki` Hybrid Architecture)

## 0. Agent Execution Rules & Windows 10 Environment Constraints
You are scaffolding a production-ready hybrid **Karpathy `llm-wiki`** repository that serves both as a local LLM-maintained research wiki and a public, read-only educational website with an AI Librarian API.

**CRITICAL WINDOWS 10 CONSTRAINTS (MUST FOLLOW):**
1. **Terminal Commands:** You are running on Windows 10 (PowerShell). Do NOT chain commands with `&&` if using Windows PowerShell 5.1; run commands sequentially or use `;`.
2. **File Encoding:** Always enforce `encoding="utf-8"` in all Python `open()`, `Path.read_text()`, and `Path.write_text()` calls to prevent Windows `cp1252` `UnicodeDecodeError` on scientific characters (`β`, `μ`, `±`, `≥`).
3. **Path Handling:** Always use `pathlib.Path` in Python 3.11+ (strictly following PEP8 conventions). Never hardcode POSIX forward-slash strings in OS calls.
4. **No Symlinks:** Do not use OS symlinks (`mklink`).

---

## 1. Target Repository Architecture

Create and maintain the following directory structure:

```text
diabetes-llm-wiki/
├── AGENTS.md                        # Karpathy llm-wiki rulebook for local Ingest, Lint, and Query workflows
├── PLAN.md                          # This implementation plan
├── .gitignore
├── raw/                             # Immutable raw source documents (Markdown extracts of studies/papers)
│   └── .gitkeep
├── scripts/                         # Local curator CLI utilities (Python 3.11+, PEP8)
│   ├── validate_wiki.py             # Checks frontmatter, broken [[wikilinks]], and index.md sync
│   └── ingest_helper.py             # Converts local text/PDF notes into standardized raw/ markdown files
├── backend/                         # Public Read-Only AI Librarian API (FastAPI, Python 3.11+)
│   ├── pyproject.toml
│   ├── .env.example
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI endpoints, CORS, rate-limiting, TTL cache
│   │   ├── config.py                # Pydantic settings (paths, LLM model via LiteLLM)
│   │   ├── safety.py                # Pre-LLM interceptors (dosing/emergency blocks + PII scrubber)
│   │   └── librarian.py             # Read-only two-step index.md -> wiki page lookup engine
│   └── tests/
│       └── test_safety_and_routing.py
└── frontend/                        # Astro + Starlight Static Wiki Website
    ├── package.json
    ├── astro.config.mjs
    ├── tsconfig.json
    └── src/
        ├── content.config.ts        # Strict Zod schema for curated non-clinical literature summaries
        ├── components/
        │   ├── SourceCard.astro     # Displays primary study DOIs, study design, and cohort details
        │   ├── DisclaimerBanner.astro # Persistent "Curated Literature — Not Medically Reviewed" banner
        │   └── LibrarianChat.astro  # Read-only "Ask the Archive" chat widget
        └── content/
            └── docs/                # The compiled `wiki/` layer rendered by Starlight
                ├── index.mdx        # Landing page + Master Catalog (Karpathy `index.md` equivalent)
                ├── catalog.md       # Machine-readable master index read by AGENTS.md and FastAPI Librarian
                ├── log.md           # Chronological operation log (Ingest / Lint / Audit history)
                ├── mechanisms/
                │   └── glycemic-variability-endothelium.md
                ├── subtypes/
                │   └── lada-pathophysiology.md
                └── comorbidities/
                    └── autoimmune-thyroid-celiac-overlap.md
```

---

## 2. Phase 1: Write `AGENTS.md` (The Local Curator Rulebook)

Create `AGENTS.md` in the root directory. It must define the exact rules for maintaining the knowledge base locally using the Karpathy `llm-wiki` pattern:

### Required Specifications inside `AGENTS.md`:
1. **Purpose & Non-Clinical Positioning:**
   - This repository is an open-access, curated literature archive on diabetes, its mechanisms, long-term consequences, and interactions with correlated diseases (comorbidities).
   - **Never** frame articles as "medically reviewed" or prescriptive medical advice. Always attribute claims to specific studies, trials, or reviews with publication year and study design (e.g., *"In a 2024 multicenter cohort study (n=1,420)..."*).
2. **Three Core Operations (Local Maintainer Only):**
   - **OPERATION 1: `INGEST <raw_file>`**
     1. Read the source file in `raw/`.
     2. Identify all relevant diabetes subtypes, physiological mechanisms, and correlated conditions/comorbidities.
     3. Create or update the relevant Markdown pages inside `frontend/src/content/docs/{mechanisms,subtypes,comorbidities}/`.
     4. Add bidirectional standard Markdown links (e.g., `[LADA Pathophysiology](/subtypes/lada-pathophysiology/)`) between related pages so mechanisms and comorbidities form an interconnected graph.
     5. Update `frontend/src/content/docs/catalog.md` (the master index) with a 1-line summary, tags, and path for every created/modified page.
     6. Append a timestamped entry to `frontend/src/content/docs/log.md` detailing which `raw/` file was ingested and which wiki files were touched.
   - **OPERATION 2: `LINT`**
     1. Scan all wiki pages and `catalog.md`.
     2. Flag contradictory findings across studies (and ensure both studies are presented with their respective cohort/methodology context rather than overwritten).
     3. Identify orphan pages lacking incoming links, broken internal links, or missing `sources` metadata in frontmatter.
     4. Log findings in `frontend/src/content/docs/log.md`.
   - **OPERATION 3: `QUERY` (Local Exploration)**
     - Read `catalog.md` first, select relevant wiki pages, and synthesize an answer. Do **not** auto-save query outputs into the wiki unless explicitly instructed by the maintainer.

---

## 3. Phase 2: Scaffold Frontend (`frontend/` — Astro + Starlight)

1. Initialize an Astro + Starlight project in `frontend/`.
2. Configure `frontend/src/content.config.ts` extending Starlight's `docsSchema` with the following custom Zod fields:
   ```typescript
   import { defineCollection, z } from 'astro:content';
   import { docsLoader } from '@astrojs/starlight/loaders';
   import { docsSchema } from '@astrojs/starlight/schema';

   export const collections = {
     docs: defineCollection({
       loader: docsLoader(),
       schema: docsSchema({
         extend: z.object({
           date_added: z.string().optional(),
           diabetes_subtypes: z.array(
             z.enum(['Type 1', 'Type 2', 'LADA', 'MODY', 'Gestational', 'General'])
           ).default(['General']),
           correlated_conditions: z.array(z.string()).default([]),
           affected_systems: z.array(
             z.enum(['Endocrine', 'Cardiovascular', 'Renal', 'Nervous', 'Immune', 'Ocular', 'Metabolic'])
           ).default([]),
           sources: z.array(
             z.object({
               title: z.string(),
               authors: z.string(),
               year: z.number(),
               study_type: z.enum([
                 'Systematic Review / Meta-Analysis',
                 'Randomized Controlled Trial (RCT)',
                 'Prospective Cohort Study',
                 'Observational / Cross-Sectional',
                 'Pathophysiology Review',
                 'Clinical Consensus Statement'
               ]),
               sample_or_scope: z.string(),
               url_or_doi: z.string(),
             })
           ).default([]),
           related_pages: z.array(z.string()).default([]),
         }),
       }),
     }),
   };
   ```
3. Create the three seed articles in `frontend/src/content/docs/`:
   - `subtypes/lada-pathophysiology.md` (covering Latent Autoimmune Diabetes in Adults, GAD65 autoantibodies, C-peptide decline rates vs. classical Type 1 and Type 2, and links to autoimmune comorbidities).
   - `comorbidities/autoimmune-thyroid-celiac-overlap.md` (covering shared HLA-DR3/DQ2 susceptibility, Hashimoto's thyroiditis, Graves' disease, and Celiac disease interactions with glycaemic absorption and variability).
   - `mechanisms/glycemic-variability-endothelium.md` (covering oxidative stress, endothelial dysfunction, and downstream microvascular consequences in retinopathy and nephropathy).
4. Populate `frontend/src/content/docs/catalog.md` with structured entries for each seed article (Title, Slug, Subtypes, Correlated Conditions, 1-sentence summary) so the backend AI Librarian can parse it deterministically.
5. Populate `frontend/src/content/docs/log.md` with the initial seed creation log entry.
6. Create `DisclaimerBanner.astro`, `SourceCard.astro`, and `LibrarianChat.astro` (a clean vanilla TS/Astro island component that sends `POST /api/ask` to the FastAPI backend and renders cited wiki links and external study DOIs).

---

## 4. Phase 3: Scaffold Read-Only AI Librarian Backend (`backend/` — Python 3.11+ / FastAPI)

Create a clean, PEP8-compliant Python 3.11+ FastAPI backend in `backend/`:

1. **`backend/app/safety.py` (Deterministic Guardrails — Pre-LLM):**
   - **Emergency Interceptor:** Regex patterns catching acute emergencies (`dka`, `ketoacidosis`, `ketones`, `passing out`, `unconscious`, `seizure`, `severe hypo`, `blood sugar under 50`, `blood sugar over 400`). Immediately return a static crisis response (`is_blocked=True`) instructing the user to contact emergency medical services, bypassing the LLM entirely.
   - **Prescriptive / Dosing Interceptor:** Regex patterns catching dosing or treatment advice (`how much insulin`, `how many units`, `calculate my bolus`, `should i inject`, `change my dose`, `what medication should i take`). Return a static refusal explaining that the archive only summarizes published research and cannot calculate doses or prescribe treatments.
   - **Personal Metric Scrubber (GDPR Article 9 Protection):** A function `scrub_personal_metrics(query: str) -> str` that strips first-person blood glucose logs, A1c values, and personal measurements before the query is sent to the LLM, ensuring zero processing or logging of personal health data.

2. **`backend/app/librarian.py` (Karpathy Two-Step `catalog.md` Retrieval Engine):**
   - **No Vector DB required.**
   - **Step 1 (Catalog Routing):** Read `frontend/src/content/docs/catalog.md` (with `encoding="utf-8"`, cached in memory via `@lru_cache` or file-mtime check). Prompt the LLM (via `litellm`, `temperature=0.0`, JSON output mode) to select up to 3 relevant page slugs from `catalog.md` that address the user's question.
   - **Step 2 (Full-Page Grounded Synthesis):** Read the selected Markdown files from `frontend/src/content/docs/` (with `encoding="utf-8"`). Pass their full contents and frontmatter `sources` to the LLM with a strict **Archive Librarian System Prompt**:
     - State only what is documented in the supplied wiki pages.
     - Explicitly mention the `study_type`, `year`, and `sample_or_scope` when summarizing findings.
     - Return both internal wiki links and external `url_or_doi` references.
     - If the wiki catalog does not contain articles covering the query, state clearly: *"This topic is not yet covered in the curated wiki archive."*

3. **`backend/app/main.py` (FastAPI Application):**
   - Provide `POST /api/ask` (accepting a user query, running `safety.py`, checking an in-memory TTL cache for identical normalized queries, calling `librarian.py`, and returning structured JSON with `answer_markdown`, `internal_wiki_links`, `external_sources`, and `disclaimer`).
   - Provide `GET /api/health` verifying that `catalog.md` is readable.
   - Include simple in-memory IP rate-limiting middleware to prevent abuse on free public hosting.

4. **`backend/tests/test_safety_and_routing.py`:**
   - Write `pytest` unit tests verifying:
     - Emergency queries trigger immediate hard blocks without calling the LLM.
     - Insulin dosing queries trigger immediate hard blocks without calling the LLM.
     - Personal glucose measurements are scrubbed from queries.
     - `catalog.md` is read with `utf-8` encoding and all listed slugs exist on disk.

---

## 5. Phase 4: Local Curator Scripts (`scripts/`)

Create `scripts/validate_wiki.py` (Python 3.11+, PEP8, `encoding="utf-8"`):
1. Scans all `.md` files in `frontend/src/content/docs/{mechanisms,subtypes,comorbidities}/`.
2. Validates that every file has valid YAML frontmatter containing `title`, `diabetes_subtypes`, `correlated_conditions`, and at least one entry in `sources`.
3. Verifies that every wiki article is listed in `frontend/src/content/docs/catalog.md` and vice versa (no orphan files or dead catalog links).
4. Exits with code `0` if clean, or prints actionable warnings with code `1`.

---

## 6. Execution Verification Checklist

Execute the steps above in order and verify each item before concluding:
- [ ] All directories and files in Section 1 exist.
- [ ] `python scripts/validate_wiki.py` runs on Windows 10 and passes with zero errors.
- [ ] `pytest backend/tests/` passes all safety interceptor and catalog integrity tests.
- [ ] `frontend/` builds cleanly (`npm install` and `npm run build` inside `frontend/`).