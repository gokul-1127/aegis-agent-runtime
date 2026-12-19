# Database migrations

Run migrations from the repository root after configuring `DATABASE_URL`:

```bash
alembic upgrade head
```

The first revision creates missing SaaS tables and backfills existing task, workflow,
workflow-step and audit rows into a restricted `Legacy workspace`. Existing users
must be invited into or otherwise assigned to that workspace by an operator before
they can access those historical records. Back up the database before migrating.
Do not run `create_all` as a production schema migration mechanism.
