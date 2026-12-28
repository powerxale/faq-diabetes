# Diabetes Literature Wiki & Read-Only AI Librarian

[![Wiki Validation](https://img.shields.io/badge/Wiki_Schema-Valid-success.svg)](scripts/validate_wiki.py)
[![Backend Tests](https://img.shields.io/badge/Pytest-Passing-success.svg)](backend/tests/)
[![Astro](https://img.shields.io/badge/Astro-Starlight-orange.svg)](frontend/)
[![Edge Worker](https://img.shields.io/badge/Cloudflare_Worker-Edge_API-f38020.svg)](frontend/src/worker.ts)
[![FastAPI](https://img.shields.io/badge/FastAPI-Read--Only-blue.svg)](backend/)

An open-access, curated scientific literature archive on **diabetes mellitus**, its molecular and physiological mechanisms, systemic complications, and inter-disease relationships (comorbidities)—paired with plain-language guides so everyday readers can understand complex medical studies clearly.

Built on a hybrid **Karpathy `llm-wiki`** architecture: an immutable, machine-curated research archive maintained locally and in CI by LLM agents, compiled as a static [Astro Starlight](https://starlight.astro.build) website, and surfaced through read-only **Cloudflare Edge Worker** (`frontend/src/worker.ts`) and **[FastAPI](https://fastapi.tiangolo.com)** (`backend/app/`) AI Librarian APIs.

---

> [!IMPORTANT]
> **Ethical & Epistemic Guardrail (Non-Clinical Positioning):**
> This repository is an informational and educational research archive. It is **not** medically reviewed and does **not** provide clinical directives, personalized medical advice, or drug dosing calculations. Any user inquiring about personal diagnosis, acute symptoms, or drug dosing is blocked and referred to emergency services or qualified healthcare providers.

---

## ✨ Key Capabilities

- **Calm Editorial & Mobile-First Reading Experience:**
  - Built with self-hosted **Newsreader** and **Inter** variable typography (`font-src 'self'`), a forest-teal single-accent palette across Light and Dark modes, mobile-scrollable tables/KaTeX equations, category breadcrumbs, and **Continue Reading** cards (`RelatedArticles.astro`).
  - Curated articles stay readable immediately on mobile: a slim non-clinical disclaimer, metadata bar (`Ask a question ↓` jump link), and **"In Plain English"** quick-guide card (`PlainSummaryCard.astro`) lead straight into the research prose, followed by compact **Connected Articles** (`RelatedArticles.astro`), a collapsible **Referenced Primary Literature & Consensus** accordion (`SourceCard.astro`), and **"Ask About This Topic"** (`LibrarianChat.astro`) at the bottom.
- **Interactive Topic Explorer & Natural-Language Routing:**
  - `/catalog/` surfaces a mobile-friendly, filterable **Topic Explorer** (`TopicExplorer.astro`) with category tabs, collapsible Diabetes Type and Body System filter chips, and instant keyword filtering across `Everyday Search Terms` (keeping `catalog.md` intact inside a collapsible disclosure below).
  - Catalog routing and deterministic keyword fallback index `Everyday Search Terms` alongside `catalog.md`, bridging lay phrases (e.g., *"Type 1.5 diabetes"*, *"tingling feet"*, *"blurry vision"*) to the relevant clinical articles.
  - The AI Guide defaults to **Plain Language** (`mode: "simple"`)—leading with a direct takeaway, defining medical terms on first use, and citing studies naturally—with a one-click toggle to **Research Detail** (`mode: "research"`). On article pages, `article_slug` uses **hybrid routing** (prioritizing catalog-routed related articles while anchoring the current article), contextual cross-article starter prompts, human-readable cited article titles (`internal_wiki_pages`), and an honest offline notice (`synthesis_offline`) when live LLM synthesis is unavailable.
- **Automated Open-Access Curation Pipeline:**
  - `scripts/fetch_sources.py` harvests quality-gated, non-retracted Open Access papers from Europe PMC, OpenAlex, and Crossref into `raw/` and `raw/manifest.json`.
  - `scripts/auto_ingest.py` synthesizes or enriches pure `.md` articles (with `plain_summary`), rebuilds `catalog.md`, logs changes in `log.md`, enforces bidirectional links, and compiles `frontend/src/data/corpus.json`.

---

## 🏛️ Repository Architecture

```text
faq-diabetes/
├── AGENTS.md                            # Karpathy llm-wiki curator rulebook & repo memory policy
├── README.md                            # Project documentation
├── SECURITY.md                          # Security policy & threat boundaries
├── .gitignore
├── .github/
│   ├── instructions/                    # Persistent workspace & security memory instructions
│   └── workflows/                       # CI tests, SAST audit, harvest, auto-ingest, Codeberg mirror
├── raw/                                 # Immutable raw source documents & paper extracts
│   ├── .gitkeep
│   └── manifest.json                    # DOI-keyed ledger tracking raw files and ingest status
├── scripts/                             # Curator & validation CLI tools
│   ├── taxonomy.yaml                    # 36-topic diabetes coverage matrix & search queries
│   ├── fetch_sources.py                 # Quality-gated Open Access harvester
│   ├── auto_ingest.py                   # Automated raw/ -> pure .md synthesizer & catalog builder
│   ├── validate_wiki.py                 # Schema validator, link integrity & --coverage checker
│   ├── ingest_helper.py                 # Pre-ingestion formatter for manual extracts
│   └── tests/
│       ├── shared_safety_vectors.json   # Cross-runtime Python/TS safety parity test vectors
│       ├── test_auto_ingest.py
│       └── test_curator_pipeline.py
├── backend/                             # Standalone read-only FastAPI Librarian service
│   ├── pyproject.toml
│   ├── requirements.lock                # Locked runtime dependencies
│   ├── requirements-dev.lock            # Locked dev/test/audit dependencies
│   ├── .env.example
│   ├── app/
│   │   ├── config.py                    # Environment, SecretStr & directory configuration
│   │   ├── safety.py                    # Pre-LLM safety gate & GDPR PII scrubbing
│   │   ├── librarian.py                 # Two-step catalog retrieval + simple/research synthesis
│   │   └── main.py                      # FastAPI routes, pure ASGI security & rate-limit middleware
│   └── tests/
│       └── test_safety_and_routing.py
└── frontend/                            # Astro + Starlight site & Cloudflare Edge Worker
    ├── package.json
    ├── astro.config.mjs                 # Starlight config, self-hosted fonts, KaTeX & SHA-256 CSP
    ├── wrangler.jsonc                   # Cloudflare Workers & rate-limiter configuration
    ├── public/
    │   ├── _headers                     # HTTP security headers (CSP, CORP, XFO, nosniff)
    │   └── favicon.svg
    ├── scripts/
    │   └── build-corpus.mjs             # Compiles catalog.md + articles into src/data/corpus.json
    └── src/
        ├── content.config.ts            # Zod schema for literature wiki collection
        ├── worker.ts                    # Edge /api/ask, /api/health & static asset handler
        ├── worker.test.ts               # Edge security, routing, mode & parity test suite
        ├── data/corpus.json             # Compiled catalog & articles for Edge Worker
        ├── lib/
        │   └── wikiCatalog.ts           # Typed build-time catalog helper & validated slug links
        ├── styles/
        │   ├── katex.css                # KaTeX display math mobile scroll containment
        │   └── theme.css                # Calm Editorial Health Journal tokens (Light + Dark)
        ├── components/
        │   ├── WikiHeader.astro         # Starlight header override with 1-tap Browse link
        │   ├── WikiHero.astro           # Compact editorial masthead with live archive stats
        │   ├── WikiPageTitle.astro      # Category breadcrumbs, metadata pills, reading time & jump link
        │   ├── HomeTopicHubs.astro      # Curated homepage category sections & body-system strip
        │   ├── TopicExplorer.astro      # Interactive filterable /catalog/ directory
        │   ├── RelatedArticles.astro    # Compact Connected Articles cards from related_pages
        │   ├── DisclaimerBanner.astro   # Persistent non-clinical literature disclaimer
        │   ├── PlainSummaryCard.astro   # Top "In Plain English" quick-guide card
        │   ├── LibrarianChat.astro      # Global & hybrid article AI Guide (safe DOM)
        │   ├── SourceCard.astro         # Collapsible primary study DOIs, study design & cohort list
        │   └── WikiMarkdownContent.astro# Starlight wrapper orchestrating articles & /catalog/
        └── content/docs/
            ├── index.mdx                # Site landing page with above-the-fold AI Guide & hubs
            ├── catalog.md               # Machine-readable master index & Everyday Search Terms
            ├── log.md                   # Chronological curation audit log
            ├── mechanisms/              # Pure .md pathophysiological pathways
            ├── subtypes/                # Pure .md diabetes classifications & boundaries
            └── comorbidities/           # Pure .md associated autoimmune & vascular conditions
```

---

## 🚀 Quickstart

### Prerequisites
- **Node.js** v22+ (v20+ supported) / npm v10+
- **Python** 3.11+ (CI tests on Python 3.12; also tested on Python 3.14)

### 1. Frontend & Cloudflare Edge Worker

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:4321` for Astro dev mode, or build and preview the full Cloudflare Worker + static site locally:

```bash
cd frontend
npm run preview
```
*(Builds `corpus.json` + static assets and runs `wrangler dev --port 8787 --persist-to .wrangler/state` to avoid Miniflare temp-directory errors on Windows; delete `frontend/.wrangler` before git operations.)*

**Automated Production Deployment:** Production deployments are handled by **Cloudflare Workers Builds** (built-in GitHub integration on `main`) configured for `Root directory: frontend`, `Build command: npm run typecheck && npm run build && npm test`, and `Deploy command: npx wrangler deploy` (with optional `PUBLIC_TURNSTILE_SITEKEY` build variable). Runtime Worker secrets (`GEMINI_API_KEY`, `TURNSTILE_SECRET`) are configured on Cloudflare via Dashboard or `npx wrangler secret put`.

### 2. Backend (FastAPI Read-Only AI Librarian)

```bash
python -m pip install -r backend/requirements-dev.lock
python -m pip install --no-deps -e ./backend

cp backend/.env.example backend/.env
uvicorn backend.app.main:app --reload --port 8000
```

Verify backend health at `http://localhost:8000/api/health`.

### 3. Verification & Automated Testing

Run all Python validation, test, and lint checks from the repository root:
```bash
python scripts/validate_wiki.py --coverage
python -m pytest backend/tests scripts/tests -v
python -m ruff check backend scripts
```

Run frontend typecheck, production build, and Cloudflare Worker parity tests:
```bash
cd frontend
npm run typecheck
npm run build
npm test
```

---

## 🛡️ Pre-LLM Safety & Privacy Guardrails

Both `frontend/src/worker.ts` and `backend/app/safety.py` enforce identical pre-LLM guardrails after Unicode `NFKC` normalization and invisible-character stripping (verified against `scripts/tests/shared_safety_vectors.json`):

1. **Unconditional Acute Emergency Blocks:** Immediate hard block on unconsciousness, passing out, fainting, seizures, convulsions, severe hypoglycemia, `coma`, and `mg/dL`, `mmol/L`, or unitless glycemic crisis thresholds (`<= 50 mg/dL`, `<= 3.0 mmol/L`, `>= 400 mg/dL`, `>= 22.0 mmol/L`), redirecting users to emergency services (`911` / `112`).
2. **Tightly Gated Educational Crisis Queries:** Terms like `DKA`, `ketoacidosis`, `ketones`, and `HHS` remain fail-closed unless the query has explicit educational framing (e.g., *"What is DKA?"*) **and** zero personal, symptom, or urgency markers—in which case a mandatory non-blocking `EMERGENCY WARNING` (`safety_notice`) banner is displayed above the answer. Scoped queries on `/comorbidities/acute-crises-dka-hhs/` also attach this warning automatically.
3. **Prescriptive / Dosing Interceptor:** Immediate hard refusal for insulin dosing, bolus calculation, or medication change requests.
4. **GDPR Article 9 PII Scrubber:** Strips personal first-person glucose logs, HbA1c values, insulin units, weight, emails, and phone numbers before LLM processing or caching.
5. **Bot & Transport Controls:** Optional Cloudflare Turnstile `siteverify` (`action: "ask"`), header-only upstream LLM credentials (`x-goog-api-key` / `Authorization: Bearer`), bounded request sizes, IPv6 `/64`-normalized rate limiting, and strict SHA-256 CSP + safe DOM rendering (`document.createElement` / `createTextNode`, zero `innerHTML`).

---

## 🧠 Karpathy Two-Step Retrieval & API Contract

Rather than relying on ungrounded generative memory or vector databases:

1. **Step 1 (Catalog Routing):** In global mode, the AI Librarian inspects `frontend/src/content/docs/catalog.md` (and `Everyday Search Terms`) to select up to 3 validated article slugs. When `article_slug` is provided on an article page, hybrid routing prioritizes catalog-routed related articles while anchoring the current article so answers connect across topics.
2. **Step 2 (Grounded Synthesis):** The engine reads the allowlist-validated Markdown pages with `utf-8` encoding and synthesizes an answer in `mode: "simple"` (plain English, default) or `mode: "research"` (technical detail), returning `internal_wiki_pages` (titles + slugs) and HTTPS-verified DOIs. When live LLM synthesis is unavailable, the API returns `synthesis_offline: true` with an honest status message and matching article/source links (never cached or disguised as a generated answer).

---

## 🛠️ Curator Operations & Automation

Local curators and scheduled GitHub Actions workflows maintain the archive using the rules in [`AGENTS.md`](AGENTS.md):

- **Harvest Open Access Sources:** `python scripts/fetch_sources.py --fill-gaps` stages peer-reviewed Open Access full text into `raw/` and `raw/manifest.json` (`ingest_status: "pending"`).
- **Automated Ingestion:** `python scripts/auto_ingest.py` converts pending `raw/*.md` files into pure `.md` wiki articles (with `plain_summary`), updates `catalog.md` and `log.md`, preserves reciprocal links, and runs `validate_wiki.py`.
- **Lint & Coverage:** `python scripts/validate_wiki.py --coverage` verifies schema conformance, `https://` citations, pure `.md` policy, link graph integrity, and taxonomy coverage.
- **Unattended Weekly Automation & Auto-Merge:** When `AUTOMATION_PAT` is configured alongside the `main-ci-gate` repository ruleset and auto-merge settings, [`.github/workflows/harvest-sources.yml`](.github/workflows/harvest-sources.yml) opens `harvest/auto-*` PRs with `--auto --squash`, passes CI/SAST checks, merges to trigger [`.github/workflows/auto-ingest.yml`](.github/workflows/auto-ingest.yml), and after the ingested PR passes checks and auto-merges, triggers Cloudflare deployment and Codeberg mirroring. Grouped minor/patch Dependabot PRs and automated weekly lockfile security refreshes (`npm audit fix` + `uv pip compile --upgrade`) are handled unattended by [`.github/workflows/weekly-deps-maintenance.yml`](.github/workflows/weekly-deps-maintenance.yml).

---

## 📄 License

This repository is licensed under the [MIT License](LICENSE) (or open educational equivalent). Primary studies referenced remain the copyright of their respective authors and publishers.
