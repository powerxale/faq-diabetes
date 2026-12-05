---
description: 'Workspace engineering memory covering Context7 MCP library verification, Windows UTF-8 paths, and cross-runtime safety parity.'
applyTo: '**'
---
# Workspace Engineering Memory

Core repository conventions and tooling workflows that persist across all sessions in `faq-diabetes`.

## Verify Libraries via Context7 MCP First

Always consult the `context7` MCP server (`resolve-library-id` then `query-docs`, one concept per call) before writing or upgrading configuration or API code for Astro, Starlight, Cloudflare Workers/Wrangler, FastAPI, Starlette, Pydantic, or LiteLLM. Pass the project's declared package version when querying docs and never include secrets or credentials in queries.

## Enforce Cross-Runtime Safety Parity

Keep `backend/app/safety.py` and `frontend/src/worker.ts` behaviorally identical for Unicode `NFKC` + zero-width normalization, `mg/dL` and `mmol/L` acute emergency blocks, insulin/dosing refusals, and GDPR Article 9 PII redaction. Verify both runtimes against `scripts/tests/shared_safety_vectors.json` using `pytest` and `node --test`.

## Maintain Windows UTF-8 & Pathlib Hygiene

Run `open()`, `read_text()`, and `write_text()` in Python with explicit `encoding="utf-8"` and `pathlib.Path` so scientific glyphs (`β-cell`, `μmol/L`, `±SD`, `≥`) remain intact. Use `;` instead of `&&` when chaining PowerShell commands.

## Keep the Frontend Canonical in `frontend/`

Install npm packages and run Astro/Wrangler builds exclusively inside `frontend/` (`npm ci`, `npm run typecheck`, `npm run build`, `npm test`) rather than the repository root. Keep `npm run typecheck` running `astro sync && tsc --noEmit` so `.astro/types.d.ts` (`astro:content`) is generated before TypeScript checks on fresh checkouts.

## Keep Python Lint & Test Suites Clean

Before committing Python changes in `backend/` or `scripts/`, run `python -m ruff check backend scripts`, `python scripts/validate_wiki.py --coverage`, and `python -m pytest backend/tests scripts/tests`. Use Python 3.11+ PEP 585/604 annotations (`list[...]`, `dict[...]`, `X | None`, `Self`, `datetime.UTC`) and catch specific exceptions rather than blind `except Exception:` (mark intentional LLM fallback catches with `# noqa: BLE001`).

## Karpathy Two-Stage Harvest vs. Ingest Workflow

Running `scripts/fetch_sources.py` (including scheduled GitHub Actions harvests) only stages Open Access papers into `raw/` and `raw/manifest.json` with `ingest_status: "pending"`; it does **not** publish pages to the website. Automated ingestion is provided by `scripts/auto_ingest.py` (`--dry-run`, `--no-llm`, `--build-corpus`) and `.github/workflows/auto-ingest.yml`: whenever changes under `raw/**` land on `main`, the workflow detects pending or newly dropped `raw/*.md` files, synthesizes or enriches `.mdx` articles in `frontend/src/content/docs/` (via Gemini 2.5 Flash when `GEMINI_API_KEY` is configured in GitHub Secrets, or deterministic fallback otherwise), updates `catalog.md`, `log.md`, `raw/manifest.json`, and `frontend/src/data/corpus.json`, runs all validation/build/test gates, and opens a PR. After merging, deploy from `frontend/` (`npm run build && npm run deploy`).

## Cloudflare Wrangler Account Binding

`frontend/wrangler.jsonc` deploys `diabetes-llm-wiki-frontend` to the `Xalengineering@proton.me` Cloudflare account (`1bf678f9ef96737d23ef81837cebf302`). If a shell or `.env` has a mismatched `CLOUDFLARE_ACCOUNT_ID`, override `$env:CLOUDFLARE_ACCOUNT_ID = "1bf678f9ef96737d23ef81837cebf302"` before running `wrangler` commands (`npx wrangler deployments list`, `npm run deploy`).
