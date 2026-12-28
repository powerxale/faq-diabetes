# Security Policy

## Scope & Positioning

The **Diabetes Literature Wiki & Read-Only AI Librarian** is an open-access, educational scientific literature archive. It does **not** process user accounts, passwords, payment data, or clinical patient records, and it is **not** a medical device or clinical decision-support system.

## Supported Versions

| Component | Branch / Version | Security Support |
|---|---|---|
| Static Wiki & Cloudflare Edge Worker (`frontend/`) | `main` | Active |
| Read-Only FastAPI Librarian (`backend/`) | `main` | Active |
| Open Access Literature Harvester (`scripts/`) | `main` | Active |

## Implemented Security Controls

- **Pre-LLM Safety & Privacy Guardrails:** Deterministic Unicode-normalized (`NFKC`, zero-width stripped) interceptors block acute glycemic emergencies (`mg/dL`, `mmol/L`, and unitless unambiguous crisis ranges) and insulin/medication dosing queries before any LLM call, and redact personal health metrics and contact identifiers (GDPR Article 9 minimization).
- **Prompt Isolation, Pure `.md` Policy & Catalog Containment:** Curated wiki category articles are pure `.md` (zero build-time JSX/ESM execution, banners/citations injected via `WikiMarkdownContent.astro`), sanitized on ingestion, and verified by `validate_wiki.py`. System prompts are separated from `<user_query>` payloads; LLM-selected wiki slugs are strictly validated against `catalog.md`, matched to `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$`, and verified via `Path.is_relative_to` (Python) and `Object.hasOwn` (Cloudflare Worker).
- **Bot Protection, Transport, CSP & Response Headers:** Fail-closed Cloudflare Turnstile `siteverify` (`action` + hostname verified), Astro SHA-256 Content Security Policy (`'wasm-unsafe-eval'` for Pagefind search, `challenges.cloudflare.com` for Turnstile), HTTP `Content-Security-Policy` (`frame-ancestors 'none'`), `Cross-Origin-Resource-Policy: same-origin`, HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/*`, DOM-only chat rendering (zero `innerHTML`), and credential-free `https://` citation links.
- **Rate Limiting & Resource Bounds:** Cloudflare Workers `ratelimits` binding and pure ASGI FastAPI rate limiting (IPv6 `/64`-normalized, `TRUSTED_PROXY_IPS`-gated) with streaming request body size caps (`RequestBodyLimitMiddleware` / incremental `ReadableStream` reader), Edge `caches.default` + LRU query caching, `maxOutputTokens` caps, and upstream fetch timeouts.
- **Continuous Security Automation:** Weekly CodeQL SAST, PR dependency review (`actions/dependency-review-action`), `bandit`, `gitleaks`, locked `zizmor` workflow SAST, automated weekly lockfile security refresh (`npm audit fix` + `uv pip compile --upgrade`) with deduplicated advisory tracking, pinned Codeberg SSH Ed25519 host key verification, and grouped Dependabot dependency updates.

## Reporting a Vulnerability

Please **do not** open public GitHub issues for suspected security vulnerabilities.

1. Use **GitHub Private Vulnerability Reporting** (`Security` -> `Advisories` -> `Report a vulnerability`) on `powerxale/faq-diabetes`.
2. Include a clear description, affected component/file path, reproduction steps or proof-of-concept, and any suggested remediation.
3. We aim to acknowledge reports within **72 hours** and provide a remediation timeline for confirmed issues.
