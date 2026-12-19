# AEGIS

**Autonomous Execution, Governance and Intelligence System**

A local-first autonomous AI agent execution platform.

## Current implementation

The repository currently contains a FastAPI backend with a task execution engine,
a deterministic mock provider, and an optional Ollama provider. The frontend,
agent orchestration, governance layer, and deployment automation are planned,
not yet implemented.

## Project structure

```
aegis-agent-runtime/
  backend/
    app/
      engine/       # Task execution engine
      models/       # SQLAlchemy ORM models
      providers/    # Provider abstraction, MockProvider, OllamaProvider
      routers/      # FastAPI routers
      schemas/      # Pydantic schemas
    tests/          # pytest test suite
    README.md       # Backend setup and provider configuration
  README.md
  ARCHITECTURE.md
  DECISIONS.md
  IMPLEMENTATION_STATUS.md
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/tasks` | Create a task |
| GET | `/api/v1/tasks` | List tasks |
| GET | `/api/v1/tasks/{task_id}` | Get a task |
| POST | `/api/v1/tasks/{task_id}/execute` | Execute a pending task |
| POST | `/api/v1/tasks/{task_id}/cancel` | Cancel a pending task |
| GET | `/api/v1/tasks/{task_id}/result` | Get execution result |

## Quick start

From the repository root:

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload
```

Open the API documentation at `http://127.0.0.1:8000/docs`.

For Ollama setup and configuration, see [backend/README.md](backend/README.md).

## Project documentation

- [Architecture](ARCHITECTURE.md)
- [Implementation status](IMPLEMENTATION_STATUS.md)
- [Technical decisions](DECISIONS.md)
