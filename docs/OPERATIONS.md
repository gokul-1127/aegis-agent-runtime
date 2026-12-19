# AEGIS operations runbook

## Local / single-host startup
1. Copy `.env.example` to `.env` and set unique, high-entropy `SECRET_KEY`, `POSTGRES_PASSWORD`, and `REDIS_PASSWORD` values.
2. Set `APP_ENV=production`, configure allowed `CORS_ORIGINS`, and choose a real provider before accepting user traffic.
3. Run `docker compose up --build -d`. The API container runs `alembic upgrade head` before Uvicorn.
4. Verify `GET /api/v1/health`, create an owner account, and test a second workspace cannot read the first workspace's task or workflow IDs.
5. Keep PostgreSQL and Redis private; expose only the API through a TLS-terminating reverse proxy. Configure firewall rules, TLS, DNS, and platform secrets outside this repository.

## Backups
Run `sh scripts/backup.sh` on a host with Docker Compose access. Copy encrypted backups off-host and define a retention policy. To restore, use `sh scripts/restore.sh <backup.sql.gz>`; this is destructive and requires explicit confirmation. Test restores regularly.

## Release checklist
- CI is green for backend Python 3.11/3.12/3.13 and frontend build.
- Run migrations against a backup copy of production data before upgrading.
- Validate PostgreSQL migration, Redis rate limiting, tenant isolation, provider credentials, CORS, TLS, log redaction, alerting, and restore procedures.
- Set production LLM provider and credentials; do not run the mock provider for customer work.
- Set resource limits and worker count at the hosting platform; use managed PostgreSQL/Redis for multi-instance deployments.
- Review access, rotate secrets, and monitor authentication failures, 429/503 responses, database saturation, and provider errors.

This repository does not contain a cloud account, DNS zone, TLS certificate, production provider credential, or hosting subscription. Deployment to a public environment must be performed in an account controlled by the operator.
