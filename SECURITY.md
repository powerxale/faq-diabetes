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

- **Pre-LLM Safety & Privacy Guardrails:** Deterministic Unicode-normalized (`NFKC`, zero-width stripped) interceptors block acute glycemic emergencies (`mg/dL` and `mmol/L`) and insulin/medication dosing queries before any LLM call, and redact personal health metrics and contact identifiers (GDPR Article 9 minimization).
- **Prompt Isolation & Catalog Containment:** System prompts are separated from untrusted `<user_query>` payloads. LLM-selected wiki slugs are strictly validated against `catalog.md`, matched to `^/(subtypes|mechanisms|comorbidities)/[a-z0-9-]+/$`, and verified via `Path.is_relative_to` (Python) and `Object.hasOwn` (Cloudflare Worker).
- **Transport, CSP & Response Headers:** Astro SHA-256 Content Security Policy, HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/*`, and `https://`-only external citation link rendering.
- **Rate Limiting & Resource Bounds:** Cloudflare Workers `ratelimits` binding and bounded FastAPI LRU rate-limiting/cache structures with strict request body size limits and upstream fetch timeouts.
- **Continuous Security Automation:** Weekly CodeQL SAST, `npm audit`, `pip-audit`, `bandit`, `gitleaks`, `zizmor`, and Dependabot dependency updates.

## Reporting a Vulnerability

Please **do not** open public GitHub issues for suspected security vulnerabilities.

1. Use **GitHub Private Vulnerability Reporting** (`Security` -> `Advisories` -> `Report a vulnerability`) on `powerxale/faq-diabetes`.
2. Include a clear description, affected component/file path, reproduction steps or proof-of-concept, and any suggested remediation.
3. We aim to acknowledge reports within **72 hours** and provide a remediation timeline for confirmed issues.
