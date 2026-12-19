# AEGIS deployment notes

## Local Docker Compose

The Compose stack runs PostgreSQL 17 and the FastAPI service. It persists
PostgreSQL data in a named volume and waits for the database health check before
starting the API.

Set a strong password in the shell before starting:

```bash
export POSTGRES_PASSWORD='replace-with-a-long-random-secret'
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

The API listens on port 8000. Open `http://localhost:8000/docs` for the
development API documentation.

To stop the stack without deleting database data:

```bash
docker compose down
```

To delete the database volume as well (destructive):

```bash
docker compose down -v
```

## Important deployment boundary

This Compose file is a reproducible single-host development/staging baseline,
not a public production deployment. Before exposing it to the internet:

- Implement real user authentication and object-/function-level authorization.
  The shared API key is not user identity or role-based access control.
- Put the API behind TLS termination and a trusted reverse proxy.
- Replace in-process rate limiting with shared Redis/API-gateway enforcement
  when running multiple workers or replicas.
- Add database migrations (for example Alembic); the current application
  initializes tables with SQLAlchemy `create_all`, which is not a migration
  strategy for evolving production schemas.
- Configure encrypted off-host backups and test restore procedures.
- Set strict CORS origins, request/body size limits, monitoring, alerting,
  secret rotation, and resource quotas.
- Configure a real LLM provider and validate its network access, model
  availability, timeout, and cost controls before enabling AI execution.

Never commit `.env` files, API keys, database passwords, or provider credentials.
