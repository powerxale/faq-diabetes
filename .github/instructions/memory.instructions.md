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
