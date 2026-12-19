# Security and deployment checklist

AEGIS is a development-stage project. Do not expose it directly to the public
internet until the controls below have been implemented and independently tested.

## Current safeguards

- Debug mode defaults to false.
- Secrets are expected to be supplied through environment variables.
- Ollama requests have a configurable timeout.
- Workflow transitions and step outcomes are recorded in an audit table.
- Optional API-key protection can be enabled for mutating API routes by setting `API_KEY`; clients must send `X-API-Key`.
- A configurable per-client, per-route sliding-window rate limiter is enabled for versioned API routes. Configure it with `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS`; rejected requests return HTTP 429 and a `Retry-After` header.
- The default provider is the deterministic mock provider.

## Required before production

- Implement and enable user authentication and authorization for every endpoint; the current shared API key is not user identity or role-based authorization.
- Replace the in-memory rate limiter with a shared Redis-backed or gateway limiter before running multiple workers; its counters reset on restart and are not shared between processes.
- Add request body-size limits and per-user quotas.
- Restrict CORS to known frontend origins.
- Use HTTPS behind a maintained reverse proxy.
- Use PostgreSQL with backups for multi-user or production workloads.
- Add secret rotation, log redaction, dependency scanning, and vulnerability response.
- Review concurrency and idempotency guarantees under the selected database.
- Run integration, load, and security tests in the deployment environment.

SQLite in the current execution engine is not a distributed queue and does not
provide exactly-once execution guarantees across multiple workers.


## SaaS implementation status

The `saas-platform` branch introduces account registration, Argon2 password hashing, signed short-lived JWT access tokens, tenant records, tenant memberships, role claims, tenant listing, and membership-checked tenant switching. This is an identity foundation only. Task and workflow CRUD/execution routes have not yet been converted to tenant-scoped queries, refresh-token rotation and revocation are not implemented, and a database migration rollout has not been validated. Do not expose this branch to the public internet or describe it as production-ready until those controls and their negative-path tests are complete.
