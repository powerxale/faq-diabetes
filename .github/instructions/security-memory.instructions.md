---
description: 'Domain security memory for frontend Astro/Cloudflare Worker, FastAPI backend, Python harvester, and GitHub Actions workflows.'
applyTo: '{frontend/**,backend/**,scripts/**,.github/**}'
---
# Security Engineering Memory

Actionable security patterns required across the Edge Worker, Astro frontend, FastAPI service, curation scripts, and CI/CD pipelines.

## Isolate LLM Prompts, Enforce Pure `.md`, and Contain Catalog Slugs

Place instructions in `systemInstruction` (Gemini REST) or `role: "system"` (OpenAI/REST) and wrap user input inside `<user_query>` tags (escaping `<source>` / `<raw_sources>` in ingestion inputs). Keep curated category articles (`subtypes/`, `mechanisms/`, `comorbidities/`) as pure `.md` (rendered with `DisclaimerBanner` and `SourceCard` via `WikiMarkdownContent.astro`), strip raw HTML/ESM/unsafe schemes in `scripts/auto_ingest.py`, and enforce `.md`-only in `scripts/validate_wiki.py`. Validate every returned slug with `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$`, confirm membership in `catalog.md`, verify `Path.resolve().is_relative_to(docs_dir.resolve())` in Python, and check `Object.hasOwn(articlesMap, slug)` in TypeScript.

## Pass Upstream Credentials in Headers Only

Store secrets in `pydantic.SecretStr` in Python and authenticate Gemini REST calls using the `x-goog-api-key` HTTP header (`Authorization: Bearer` for OpenAI) with timeouts (`AbortSignal.timeout(...)` / `httpx.AsyncClient(timeout=...)`), never via `?key=` URL query parameters. Log unexpected failures internally with a `crypto.randomUUID()` / `uuid4()` reference ID and return generic 500 error messages to clients. Keep `/api/health` free of host filesystem paths and key-presence flags. Keep Wrangler secrets in `.dev.vars` (gitignored).

## Enforce Safe DOM Construction, CSP, Turnstile, and HTTPS-Only Citations

Render all dynamic output in `LibrarianChat.astro` using `document.createElement` and `document.createTextNode` (zero `innerHTML`) after checking `new URL(u).protocol === "https:"` with no credentials (or the internal slug regex). Maintain Astro SHA-256 `security.csp` (`'wasm-unsafe-eval'` for Pagefind, `challenges.cloudflare.com` for Turnstile, and `scriptDirective.hashes` for static Starlight `<script is:inline>` blocks) alongside HTTP `Content-Security-Policy` (`frame-ancestors 'none'`) and `Cross-Origin-Resource-Policy: same-origin` in `frontend/public/_headers`. Verify Turnstile tokens server-side (`action === "ask"`, `TURNSTILE_HOSTNAMES`) after pre-LLM emergency/dosing safety checks; keep unconditional emergency blocks (unconsciousness, seizures, severe hypo, `coma`, glucose thresholds) strict while gating educational DKA/ketones/HHS queries on explicit educational framing with zero personal/symptom/urgency markers and mandatory `safety_notice` emergency banners.

## Bound Runtime Resources and Harden Supply Chain

Ensure streaming payload byte caps (`<= 4096` bytes via `ReadableStream` on Edge `/api/ask`, `<= 8192` bytes via `RequestBodyLimitMiddleware` on FastAPI), `2 <= query.length <= 1000`, `maxOutputTokens` budgets, IPv6 `/64`-normalized rate limits (`ASK_RATE_LIMITER` / pure ASGI `RateLimitMiddleware`), Edge `caches.default` + bounded `OrderedDict` LRU caches, and pure ASGI middleware ordering (`SecurityHeaders -> TrustedHost -> CORS -> RequestBodyLimit -> RateLimit`). Parse external JATS XML exclusively via `defusedxml` under a streaming 15 MB limit and HTTPS-only redirect validation, install Python deps from `backend/requirements-dev.lock`, start multi-line GitHub Actions bash `run:` steps with `set -euo pipefail` (initializing `mktemp` files and `chmod 600` before `trap`/writing secrets), gate automated Cloudflare production deployments (`.github/workflows/deploy-cloudflare.yml`) on `npm run typecheck`, `npm run build`, and `npm test` using `contents: read`, pinned action SHAs, and `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID` secrets, enforce the 6 required CI/CodeQL/audit checks on `main` PRs via the `main-ci-gate` repository ruleset and authenticate workflow PRs via repo-scoped `AUTOMATION_PAT` with `gh auth setup-git --hostname github.com` (avoiding inline token URLs in `git push`), verify Codeberg's pinned SSH Ed25519 fingerprint in CI, pin GitHub Actions to full commit SHAs with minimal permissions, and keep `npm audit`, `pip-audit`, `bandit`, and `zizmor` passing.
