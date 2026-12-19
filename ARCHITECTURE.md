# AEGIS Architecture

## Overview

AEGIS is a local-first AI task execution platform. The repository contains a
FastAPI backend, provider abstraction, dependency-aware workflow engine, audit
records, and a Next.js dashboard.

## Components

- **API:** FastAPI REST endpoints under `/api/v1`.
- **Persistence:** SQLAlchemy models with SQLite as the development default.
- **Providers:** deterministic MockProvider and optional Ollama HTTP provider.
- **Task engine:** executes individual tasks and tracks task lifecycle.
- **Workflow engine:** sequentially executes steps in dependency order, passes
  prerequisite outputs to dependent steps, blocks dependants after prerequisite
  failure, and records workflow audit events.
- **Dashboard:** Next.js interface for viewing task status and recent activity.

## Workflow semantics

Workflow dependencies refer to earlier step positions. A step runs only after
all declared prerequisites complete successfully. Independent steps continue
even if another branch fails. The first implementation is sequential, not
parallel. A workflow is marked FAILED if any step fails or is blocked.

## Runtime and safety boundaries

SQLite is intended for local development and single-instance use. The current
engine is not a distributed job queue and does not claim exactly-once execution
across multiple workers. Authentication, authorization, rate limiting, and
production-grade secret management remain deployment requirements; see
[Security](docs/SECURITY.md).

## Local development

Backend:

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
NEXT_PUBLIC_AEGIS_API_URL=http://localhost:8000 npm run dev
```

Docker:

```bash
docker compose up --build
```
