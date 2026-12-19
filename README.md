# AEGIS

**Autonomous Execution, Governance and Intelligence System**

A local-first AI task execution platform.

## Implemented components

- FastAPI backend with task creation, listing, execution, cancellation, and results.
- Provider abstraction with deterministic MockProvider and optional Ollama provider.
- Dependency-aware sequential workflows with prerequisite output passing.
- Workflow audit events for creation, start, step outcomes, and completion.
- Next.js dashboard for recent task activity.
- Dockerfile and Docker Compose development deployment scaffold.
- GitHub Actions CI for backend tests and frontend production build.

## Project structure

```
aegis-agent-runtime/
  backend/
    app/
      engine/       # Task and workflow execution
      models/       # SQLAlchemy task, workflow, and audit models
      providers/    # Mock and Ollama providers
      routers/      # FastAPI task and workflow APIs
      schemas/      # Pydantic request/response schemas
    tests/
  frontend/         # Next.js dashboard
  docs/             # Architecture and security documentation
  .github/workflows/
  Dockerfile
  docker-compose.yml
```

## Quick start

Backend:

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload
```

Frontend in another terminal:

```bash
cd frontend
npm install
NEXT_PUBLIC_AEGIS_API_URL=http://localhost:8000 npm run dev
```

API documentation: `http://localhost:8000/docs`.

## Provider configuration

The default is the mock provider. For Ollama, configure `LLM_PROVIDER=ollama`,
`OLLAMA_BASE_URL`, and `OLLAMA_MODEL` in the backend environment. See
[backend/README.md](backend/README.md).

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Security and production checklist](docs/SECURITY.md)
- [Implementation status](IMPLEMENTATION_STATUS.md)
