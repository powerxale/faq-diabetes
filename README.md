# Diabetes Literature Wiki & Read-Only AI Librarian

[![Wiki Validation](https://img.shields.io/badge/Wiki_Schema-Valid-success.svg)](scripts/validate_wiki.py)
[![Backend Tests](https://img.shields.io/badge/Pytest-Passing-success.svg)](backend/tests/)
[![Astro](https://img.shields.io/badge/Astro-Starlight-orange.svg)](frontend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Read--Only-blue.svg)](backend/)

An open-access, curated scientific literature archive on **diabetes mellitus**, its molecular and physiological mechanisms, systemic complications, and inter-disease relationships (comorbidities). 

Built on a hybrid **Karpathy `llm-wiki`** architecture: an immutable, machine-curated research archive maintained locally by LLM agents, compiled as a static [Astro Starlight](https://starlight.astro.build) website, and surfaced through a read-only [FastAPI](https://fastapi.tiangolo.com) AI Librarian service.

---

> [!IMPORTANT]
> **Ethical & Epistemic Guardrail (Non-Clinical Positioning):**
> This repository is an informational and educational research archive. It is **not** medically reviewed and does **not** provide clinical directives, personalized medical advice, or drug dosing calculations. Any user inquiring about personal diagnosis, symptom triage, or drug dosing must be referred to qualified healthcare providers.

---

## 🏛️ Repository Architecture

```text
faq-diabetes/
├── AGENTS.md                        # Karpathy llm-wiki local curator rulebook
├── PLAN.md                          # Scaffolding and verification specification
├── README.md                        # Project documentation
├── .gitignore
├── raw/                             # Immutable raw source documents & paper extracts
│   └── .gitkeep
├── scripts/                         # Local curator CLI tools
│   ├── validate_wiki.py             # Schema validator & link integrity checker
│   └── ingest_helper.py             # Pre-ingestion formatter for raw/ extracts
├── backend/                         # Public read-only FastAPI Librarian service
│   ├── pyproject.toml
│   ├── .env.example
│   ├── app/
│   │   ├── config.py                # Environment & directory configuration
│   │   ├── safety.py                # Regex safety & GDPR PII scrubbing guardrails
│   │   ├── librarian.py             # Two-step catalog retrieval engine
│   │   └── main.py                  # API routes & rate-limiting middleware
│   └── tests/
│       └── test_safety_and_routing.py
└── frontend/                        # Astro + Starlight static research website
    ├── package.json
    ├── astro.config.mjs
    ├── tsconfig.json
    └── src/
        ├── content.config.ts        # Zod schema for literature wiki collection
        ├── components/
        │   ├── SourceCard.astro     # Primary study DOIs, study design & cohort card
        │   ├── DisclaimerBanner.astro # Persistent literature disclaimer banner
        │   └── LibrarianChat.astro  # Read-only "Ask the Archive" chat widget
        └── content/docs/
            ├── index.mdx            # Site landing page & interactive explorer
            ├── catalog.md           # Machine-readable master index (deterministic routing)
            ├── log.md               # Chronological curation audit log
            ├── mechanisms/          # Pathophysiological pathways
            ├── subtypes/            # Diabetes classifications & diagnostic boundaries
            └── comorbidities/       # Associated autoimmune & metabolic conditions
```

---

## 🚀 Quickstart

### Prerequisites
- **Node.js** v20+ / npm v10+
- **Python** 3.11+ (tested on Python 3.14 with `uv`)

### 1. Frontend (Astro + Starlight Static Site)

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:4321` to explore the literature wiki and interactive AI Librarian interface.

To build the static production site:
```bash
npm run build
```

### 2. Backend (FastAPI Read-Only AI Librarian)

```bash
cd backend
# Optional: create a virtualenv or use uv
uv pip install -e ".[dev]"

# Copy environment template
cp .env.example .env

# Run development server
uvicorn backend.app.main:app --reload --port 8000
```

Verify backend health at `http://localhost:8000/api/health`.

### 3. Verification & Automated Testing

Run the full backend test suite (pre-LLM safety interceptors, PII scrubbing, catalog integrity):
```bash
python -m pytest backend/tests/
```

Run the wiki content and link integrity validator:
```bash
python scripts/validate_wiki.py
```

---

## 🛡️ Pre-LLM Safety & Privacy Guardrails

The FastAPI Librarian enforces deterministic, pre-LLM interceptors before any model invocation:

1. **Acute Emergency Interceptor:** Immediate hard block on queries referencing diabetic ketoacidosis (`DKA`), severe hypoglycemia/hyperglycemia thresholds (e.g., `< 50 mg/dL` or `> 400 mg/dL`), seizures, or unconsciousness, redirecting users to emergency services.
2. **Prescriptive / Dosing Interceptor:** Immediate hard refusal for insulin dosing, bolus calculation, or medication alteration requests.
3. **GDPR Article 9 PII Scrubber:** Strips personal first-person health metrics (blood glucose logs, HbA1c values, insulin units) before processing.

---

## 🧠 Karpathy Two-Step Retrieval Pattern

Rather than relying on ungrounded generative memory or heavy vector databases:

1. **Step 1 (Catalog Routing):** The AI Librarian inspects `frontend/src/content/docs/catalog.md` to select up to 3 relevant wiki article slugs.
2. **Step 2 (Grounded Full-Page Synthesis):** The backend reads the selected Markdown files with strict `utf-8` encoding and synthesizes an evidence-backed response citing specific study designs, publication years, sample cohorts, and primary study DOIs.

---

## 🛠️ Local Curator Operations

Curators and LLM agents maintain the archive using the 3 core operations defined in [`AGENTS.md`](AGENTS.md):

- `INGEST <raw_file>`: Parse source extracts from `raw/`, generate structured wiki articles in `frontend/src/content/docs/`, update `catalog.md`, and record in `log.md`.
- `LINT`: Run `python scripts/validate_wiki.py` to audit schema conformance, broken links, and catalog synchronization.
- `QUERY`: Synthesize research grounded exclusively in curated pages without modifying wiki files.

---

## 📄 License

This repository is licensed under the [MIT License](LICENSE) (or open educational equivalent). Primary studies referenced remain the copyright of their respective authors and publishers.
