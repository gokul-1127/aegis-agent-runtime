# Security and deployment checklist

AEGIS is a development-stage project. Do not expose it directly to the public
internet until the controls below have been implemented and independently tested.

## Current safeguards

- Debug mode defaults to false.
- Secrets are expected to be supplied through environment variables.
- Ollama requests have a configurable timeout.
- Workflow transitions and step outcomes are recorded in an audit table.
- Optional API-key protection can be enabled for mutating API routes by setting `API_KEY`; clients must send `X-API-Key`.
- The default provider is the deterministic mock provider.

## Required before production

- Implement and enable authentication and authorization for every mutating endpoint.
- Add request rate limits and payload-size limits.
- Restrict CORS to known frontend origins.
- Use HTTPS behind a maintained reverse proxy.
- Use PostgreSQL with backups for multi-user or production workloads.
- Add secret rotation, log redaction, dependency scanning, and vulnerability response.
- Review concurrency and idempotency guarantees under the selected database.
- Run integration, load, and security tests in the deployment environment.

SQLite in the current execution engine is not a distributed queue and does not
provide exactly-once execution guarantees across multiple workers.
