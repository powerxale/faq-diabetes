---
description: 'Domain security memory for frontend Astro/Cloudflare Worker, FastAPI backend, Python harvester, and GitHub Actions workflows.'
applyTo: '{frontend/**,backend/**,scripts/**,.github/**}'
---
# Security Engineering Memory

Actionable security patterns required across the Edge Worker, Astro frontend, FastAPI service, curation scripts, and CI/CD pipelines.

## Isolate LLM Prompts and Contain Catalog Slugs

Place instructions in `systemInstruction` (Gemini REST) or `role: "system"` (LiteLLM) and wrap user input inside `<user_query>` tags. Validate every returned slug with `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$`, confirm membership in `catalog.md`, verify `Path.resolve().is_relative_to(docs_dir.resolve())` in Python, and check `Object.hasOwn(articlesMap, slug)` in TypeScript.

## Pass Upstream Credentials in Headers Only

Authenticate Gemini REST calls using the `x-goog-api-key` HTTP header with `AbortSignal.timeout(...)`, never via `?key=` URL query parameters. Log unexpected failures internally with a `crypto.randomUUID()` / `uuid4()` reference ID and return generic 500 error messages to clients. Keep `/api/health` free of host filesystem paths and key-presence flags. Keep Wrangler secrets in `.dev.vars` (gitignored).

## Enforce Safe DOM Construction, CSP, and HTTPS-Only Citations

Render dynamic links in Astro components using `document.createElement` and `textContent` after checking `new URL(u).protocol === "https:"` (or the internal slug regex). Maintain Astro SHA-256 `security.csp` alongside Cloudflare `frontend/public/_headers` security headers.

## Bound Runtime Resources and Harden Supply Chain

Enforce payload byte caps (`<= 4096` bytes on Edge `/api/ask`, `<= 8192` bytes on FastAPI), `2 <= query.length <= 1000`, Cloudflare `ASK_RATE_LIMITER` binding, and bounded `OrderedDict` LRU maps in FastAPI. Parse external JATS XML exclusively via `defusedxml`, pin GitHub Actions to full commit SHAs with minimal permissions, and keep `npm audit`, `pip-audit`, `bandit`, and `zizmor` passing. Ensure GitHub **Dependency Graph** is enabled in repository Settings → Code security so `actions/dependency-review-action` succeeds on pull requests.
