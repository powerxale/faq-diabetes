---
description: 'Workspace engineering memory covering Context7 MCP library verification, Windows UTF-8 paths, and cross-runtime safety parity.'
applyTo: '**'
---
# Workspace Engineering Memory

Core repository conventions and tooling workflows that persist across all sessions in `faq-diabetes`.

## Verify Libraries via Context7 MCP First

Always consult the `context7` MCP server (`resolve-library-id` then `query-docs`, one concept per call) before writing or upgrading configuration or API code for Astro, Starlight, Cloudflare Workers/Wrangler, FastAPI, Starlette, Pydantic, or `httpx`. Pass the project's declared package version when querying docs and never include secrets or credentials in queries.

## Enforce Cross-Runtime Safety Parity & Plain-Language Modes

Keep `backend/app/safety.py` and `frontend/src/worker.ts` behaviorally identical for Unicode `NFKC` + zero-width normalization, unconditional acute emergency blocks (unconsciousness, seizures, severe hypoglycemia, `coma`, `mg/dL`/`mmol/L`/unitless glucose crisis thresholds), the tightly gated educational DKA/ketones/HHS path (allowed only with explicit educational framing and zero personal/symptom/urgency markers, attaching `safety_notice`), insulin/dosing refusals, and GDPR Article 9 PII redaction. Verify both runtimes against `scripts/tests/shared_safety_vectors.json` (`blocked_emergency`, `blocked_dosing`, `allowed_scientific`, `allowed_educational_with_notice`, `pii_scrubbing`) using `python -m pytest` and `node --test`.

Keep `/api/ask` parameters (`mode`: `"simple" | "research"`, default `"simple"`; optional allowlist-validated `article_slug` fast-path skipping Step 1 routing) and versioned cache keys (`v2|<mode>|<slug>|<query>`) synchronized across `frontend/src/worker.ts` and `backend/app/`. Note that scoped queries to `/comorbidities/acute-crises-dka-hhs/` automatically attach `safety_notice`.

## Maintain Windows UTF-8 & Pathlib Hygiene

Run `open()`, `read_text()`, and `write_text()` in Python with explicit `encoding="utf-8"` and `pathlib.Path` so scientific glyphs (`β-cell`, `μmol/L`, `±SD`, `≥`) remain intact. Use `;` instead of `&&` when chaining PowerShell commands.

## Keep the Frontend Canonical in `frontend/`

Install npm packages and run Astro/Wrangler builds exclusively inside `frontend/` (`npm ci`, `npm run typecheck`, `npm run build`, `npm test`) rather than the repository root. Keep `npm run typecheck` running `astro sync && tsc --noEmit` so `.astro/types.d.ts` (`astro:content`) is generated before TypeScript checks on fresh checkouts.

## Keep Python Lint & Test Suites Clean

Before committing Python changes in `backend/` or `scripts/`, run `python -m ruff check backend scripts`, `python scripts/validate_wiki.py --coverage`, and `python -m pytest backend/tests scripts/tests`. Use Python 3.11+ PEP 585/604 annotations (`list[...]`, `dict[...]`, `X | None`, `Self`, `datetime.UTC`) and catch specific exceptions rather than blind `except Exception:` (mark intentional LLM fallback catches with `# noqa: BLE001`).

## Karpathy Two-Stage Harvest vs. Ingest Workflow

Running `scripts/fetch_sources.py` (including scheduled GitHub Actions harvests via `.github/workflows/harvest-sources.yml`, scheduled off-minute at `17 6 * * 1` UTC alongside `ci-quality-and-tests.yml` at `11 2 * * 1,4` and `security-audit.yml` at `23 4 * * 1` with `all` priority fallback so P1/P2 gaps are also filled and Monday `:00` UTC cron congestion is avoided) only stages Open Access papers into `raw/` and `raw/manifest.json` with `ingest_status: "pending"`; it does **not** publish pages to the website. `fetch_sources.py` uses a 60s read / 15s connect `httpx.Timeout` with 4 retries and isolates per-topic `httpx.HTTPError` failures so a transient Europe PMC timeout on one topic does not abort the batch or lose manifest progress. Automated ingestion is provided by `scripts/auto_ingest.py` (`--dry-run`, `--no-llm`, `--build-corpus`) and `.github/workflows/auto-ingest.yml`: whenever changes under `raw/**` land on `main`, the workflow detects pending or newly dropped `raw/*.md` files (as well as already-ingested manifest entries reused via `[REUSE]` for additional `topic_ids` whose `target_wiki_slugs[0]` is not yet recorded in `ingested_into_slugs`), synthesizes or enriches pure `.md` articles in `frontend/src/content/docs/` (with `plain_summary` frontmatter via Gemini 2.5 Flash when `GEMINI_API_KEY` is configured in GitHub Secrets, or deterministic fallback otherwise), updates `catalog.md` (including `Everyday Search Terms`), `log.md`, `raw/manifest.json`, and `frontend/src/data/corpus.json`, runs all validation/build/test gates, and opens a PR. Both `.github/workflows/harvest-sources.yml` and `.github/workflows/auto-ingest.yml` authenticate PR creation and `gh pr merge --auto --squash` via `secrets.AUTOMATION_PAT` (falling back to `GITHUB_TOKEN`) and `gh auth setup-git --hostname github.com`, gated by the active `main-ci-gate` branch ruleset (`required_approving_review_count: 0`, 6 required CI/CodeQL/audit checks, `allow_auto_merge: true`, `delete_branch_on_merge: true`), so scheduled runs chain unattended through `auto-ingest.yml`, `deploy-cloudflare.yml`, and `mirror-codeberg.yml`.

## Cloudflare Wrangler Account Binding & Automated CI Deployment

`frontend/wrangler.jsonc` deploys `diabetes-llm-wiki-frontend` to the `Xalengineering@proton.me` Cloudflare account (`1bf678f9ef96737d23ef81837cebf302`). Production deployments run automatically on every push to `main` (and via `workflow_dispatch`) through `.github/workflows/deploy-cloudflare.yml`, which gates deployment on `npm run typecheck`, `npm run build`, and `npm test` using GitHub Secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` (with optional `vars.PUBLIC_TURNSTILE_SITEKEY`). Note that Cloudflare Worker runtime secrets (`GEMINI_API_KEY`, `TURNSTILE_SECRET`) are managed separately on Cloudflare via `npx wrangler secret put`. For local Wrangler CLI usage, if a shell or `.env` has a mismatched `CLOUDFLARE_ACCOUNT_ID`, override `$env:CLOUDFLARE_ACCOUNT_ID = "1bf678f9ef96737d23ef81837cebf302"` before running `wrangler` commands (`npx wrangler deployments list`, `npm run deploy`). When running `wrangler dev` locally on Windows, pass `--persist-to .wrangler/state` (and delete `frontend/.wrangler` before git operations) to avoid Miniflare `email:store-disk` temp-directory startup failures.

## Harden CI Bash Scripts & Codeberg Mirroring

Always start multi-line bash `run:` blocks in `.github/workflows/` with `set -euo pipefail`. Check secret presence safely under `set -u` (`if [ -z "${SECRET:-}" ]; then ...`), initialize every temporary file explicitly (`KEY_FILE="$(mktemp)"`, `KNOWN_TMP="$(mktemp)"`) and run `chmod 600 "$KEY_FILE"` **before** `trap 'rm -f ...' EXIT` and before writing secret content—an uninitialized `$KEY_FILE` caused `.github/workflows/mirror-codeberg.yml` to fail on `printf ... > "$KEY_FILE"` (`: No such file or directory`). Keep Codeberg's pinned SSH Ed25519 host key fingerprint check (`SHA256:mIlxA9k46MmM6qdJOdMnAQpzGxF4WIVVL+fj+wZbw0g`).

## Starlight Theme Tokens, `not-content`, Editorial Overrides & CSP Inline Hashes

In Starlight, `--sl-color-white` and `--sl-color-gray-5` invert between light and dark themes; never use `--sl-color-white` as a literal light background in custom Astro components. Use explicit light/dark `--wiki-*` tokens in `frontend/src/styles/theme.css` (and self-hosted `@fontsource-variable/inter` + `@fontsource-variable/newsreader` optical-sizing fonts bundled into `dist/_astro/` rather than Google Fonts CDN, keeping `font-src 'self' data:` strict). Always add Starlight's `not-content` class (and `data-pagefind-ignore` on navigation/explorer/UI chrome) to custom Astro components inside `.sl-markdown-content`. Keep `frontend/public/favicon.svg` present, override only `Header` (`WikiHeader.astro`), `Hero` (`WikiHero.astro`), `PageTitle` (`WikiPageTitle.astro`), and `MarkdownContent` (`WikiMarkdownContent.astro`)—leaving `ThemeProvider`, `Sidebar`, and `Search` untouched so Starlight's static `<script is:inline>` SHA-256 hashes in `frontend/astro.config.mjs` stay valid. Keep `frontend/src/content/docs/catalog.md` untouched on disk for curator scripts/AI routing, while rendering `TopicExplorer.astro` (powered by `frontend/src/lib/wikiCatalog.ts`) above a collapsible raw-catalog `<details>` wrapper on `/catalog/`. Keep article `LibrarianChat` instances `collapsible` (`compact collapsible`) above prose and render `RelatedArticles.astro` below `SourceCard.astro`.

## Mandatory Repo Memory & `README.md` Maintenance

Every notable code change, bug fix, architectural shift, or CI lesson MUST update `.github/instructions/memory.instructions.md` (and `.github/instructions/security-memory.instructions.md` for security or workflow-hardening changes). Additionally, whenever changes affect repository structure, user-facing features, safety behavior, CLI commands, API contracts, or deployment steps, update `README.md` in the same change set.
