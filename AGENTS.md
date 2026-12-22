# AGENTS.md — Local Curator & Engineering Guide (`faq-diabetes`)

Welcome to the **Diabetes Literature Wiki & Read-Only AI Librarian** (hybrid Karpathy `llm-wiki` archive, static Starlight site, and read-only FastAPI + Cloudflare Worker librarian).

---

## 1. Ethical & Epistemic Guardrails (Non-Clinical Positioning)
1. **Informational & Educational Scope Only**: Open-access scientific literature archive only. **NEVER** frame articles or responses as "medically reviewed," clinical directives, treatment recommendations, or personalized medical advice. Refer personal diagnosis/dosing/symptom questions to qualified healthcare providers.
2. **Strict Attribution & Contextualization**: Attribute empirical claims to specific studies with publication year, study design, and sample size/scope. When evidence is mixed or conflicting, preserve both perspectives with their study designs—never homogenize conflicting data.
3. **Windows 10 Execution Constraints**:
   - Always pass `encoding="utf-8"` in Python file I/O (`β-cell`, `μmol/L`, `±SD`, `HbA1c ≥ 6.5%`).
   - Use `pathlib.Path` in Python 3.11+ (no hardcoded POSIX paths).
   - In Windows PowerShell 5.1, separate commands with `;` (never `&&`).

---

## 2. Repository Layout & Curator Runbook
- `raw/` (`manifest.json`): Immutable source papers & DOI-keyed ingest ledger.
- `scripts/`: `taxonomy.yaml`, `fetch_sources.py`, `auto_ingest.py`, `validate_wiki.py`, `ingest_helper.py`, `tests/shared_safety_vectors.json`.
- `backend/app/`: `config.py`, `safety.py`, `librarian.py`, `main.py`, `tests/`.
- `frontend/src/`: `content.config.ts` (Zod schema), `worker.ts` (Cloudflare Edge Worker `/api/ask`, `/api/health`), `components/`, `scripts/build-corpus.mjs`, `content/docs/{index.mdx,catalog.md,log.md,mechanisms/,subtypes/,comorbidities/}`.
- **Curator Operations & Frontmatter Schema**: Whenever harvesting, ingesting (`INGEST`), linting (`LINT`), querying (`QUERY`), or editing wiki articles, load the project skill [`.agents/skills/wiki-curator/SKILL.md`](./.agents/skills/wiki-curator/SKILL.md).

---

## 3. Engineering, Context7 MCP & Security Guardrails
1. **Targeted `context7` MCP Lookup**: When adding, upgrading, debugging, or modifying framework/library integrations (**Astro**, **Starlight**, **Cloudflare Workers / Wrangler**, **FastAPI**, **Starlette**, **Pydantic**, **httpx**), query `context7` (`resolve-library-id` → `query-docs`, single-concept queries) instead of relying on pre-training memory. Never include API keys or private data in queries.
2. **Secret & Transport Hygiene**: Pass upstream LLM keys strictly via HTTP headers (`x-goog-api-key`, `Authorization: Bearer`) using `SecretStr` in Python; never append `?key=...` to URLs. Keep `.env` / `.dev.vars*` untracked. Never leak raw exceptions, stack traces, or host paths in HTTP responses.
3. **Pre-LLM Safety Parity & Prompt Isolation**: Normalize queries with Unicode `NFKC` and strip zero-width/control chars before safety regexes. Keep emergency blocks (unit-explicit & unitless thresholds), dosing refusals, and GDPR Art. 9 PII redaction identical across `backend/app/safety.py` and `frontend/src/worker.ts` (verified via `scripts/tests/shared_safety_vectors.json`). Wrap untrusted user input in `<user_query>` tags and enforce Turnstile `siteverify` (`action: "ask"`, `TURNSTILE_HOSTNAMES`) on non-emergency queries when configured.
4. **Path Containment, Pure `.md` Policy & Safe DOM**: Category articles (`subtypes/`, `mechanisms/`, `comorbidities/`) must be pure `.md` (no raw HTML, ESM `import`/`export`, or non-`https://` links). Validate LLM-selected slugs against `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$` + `catalog.md` membership, and enforce `Path.resolve().is_relative_to(docs_dir.resolve())` (Python) / `Object.hasOwn(...)` (TS). Build interactive DOM with `createElement`/`createTextNode` (zero `innerHTML`).
5. **Supply Chain & CI Security**: Parse external XML exclusively with `defusedxml` (15 MB streaming ceiling, HTTPS-only redirects). Keep `backend/requirements*.lock` audited via `pip-audit`, pin Codeberg's SSH Ed25519 fingerprint, and pin GitHub Actions to full commit SHAs with least-privilege `permissions` and `timeout-minutes`.

---

## 4. Repo Memory & `README.md` Maintenance
1. **Repo Memory**: On notable features, non-trivial bug/CI fixes, tooling changes, or new pitfalls, update `.github/instructions/memory.instructions.md` (and `security-memory.instructions.md` when security/CI controls are affected).
2. **`README.md` Sync**: Review and update `README.md` in the same change set whenever layout, features, safety guardrails, API contracts, scripts, or deploy workflows change.
