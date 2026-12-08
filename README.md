# AEGIS

**Autonomous Execution, Governance and Intelligence System**

AEGIS is a local-first platform for creating, executing, monitoring, and cancelling AI-agent tasks through a modular backend. The project is being developed with an emphasis on explicit task states, provider isolation, testability, and lightweight local development.

## Project Status

**Current milestone: Phase 2 — Task Execution Engine**

The documented Phase 2 implementation includes:
- A task model with UUIDs, JSON payloads, status, and timestamps.
- A task lifecycle with `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, and `CANCELLED` states.
- A provider abstraction (`BaseProvider`) and deterministic `MockProvider` for development and tests.
- An `ExecutionEngine` with task execution, cancellation, transaction safety, and duplicate-execution prevention.
- REST endpoints for task creation, listing, retrieval, execution, cancellation, and results.
- A documented test run of **44 passing tests**.

The current provider is a mock implementation. A production LLM provider and multi-step agent orchestration are future milestones, not completed capabilities.

## Architecture

| Component | Technology / responsibility |
|---|---|
| API backend | Python, FastAPI, REST endpoints |
| Data layer | SQLAlchemy 2.x; SQLite for development |
| Validation | Pydantic v2 request and response schemas |
| Provider layer | `BaseProvider` abstraction with `MockProvider` |
| Execution | Task lifecycle orchestration and state transitions |
| Tests | pytest |
| Frontend | Next.js application directory; see project status documentation for implementation state |

### Task lifecycle

```text
PENDING --execute--> RUNNING --success--> COMPLETED
   |                    |
   |                    +--error-------> FAILED
   |
   +--cancel---------------------------> CANCELLED
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/tasks` | Create a task |
| GET | `/api/v1/tasks` | List tasks (paginated and filterable) |
| GET | `/api/v1/tasks/{task_id}` | Retrieve a task |
| POST | `/api/v1/tasks/{task_id}/execute` | Execute a pending task |
| POST | `/api/v1/tasks/{task_id}/cancel` | Cancel a pending task |
| GET | `/api/v1/tasks/{task_id}/result` | Retrieve execution result |

## Repository layout

```text
aegis/
  backend/
    app/
      engine/       # Task execution engine
      models/       # SQLAlchemy models
      providers/    # Provider interface and MockProvider
      routers/      # FastAPI routes
      schemas/      # Pydantic schemas
    tests/          # pytest suite
  frontend/         # Next.js application
  docs/             # Design and architecture documentation
  benchmarks/       # Benchmarking tests
  scripts/          # Utility scripts
```

## Getting Started

1. Follow the backend setup instructions in [backend/README.md](backend/README.md).
2. Follow the frontend setup instructions in [frontend/README.md](frontend/README.md).
3. Review the API routes and schemas in `backend/app/`.

## Continuous integration

GitHub Actions runs the backend test suite on pushes and pull requests targeting `master` or `main`. The workflow uses Python 3.12, installs `backend/requirements.txt`, and runs `python -m pytest -q` from the `backend/` directory.

## Engineering decisions

- **Local-first development:** SQLite keeps the development setup lightweight.
- **Provider abstraction:** the execution engine depends on an interface rather than a specific model vendor.
- **Deterministic testing:** `MockProvider` supports predictable success, failure, delay, and timeout scenarios.
- **Explicit lifecycle:** task state transitions make execution outcomes inspectable.
- **Testability:** backend modules are covered by a pytest suite.

## Roadmap

- Integrate a real local or hosted LLM provider (Ollama is documented as a candidate).
- Add multi-step agent orchestration and task dependencies.
- Complete and document the frontend task dashboard.
- Add repeatable benchmark results and deployment guidance.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Architecture diagrams](docs/ARCHITECTURE_DIAGRAM.md)
- [Implementation status](IMPLEMENTATION_STATUS.md)
- [Architecture decisions](DECISIONS.md)

## Scope and limitations

AEGIS is an actively developed project. The current documented execution path uses `MockProvider`; it should not be represented as a production autonomous agent or as supporting real-world LLM execution until a real provider and its safety controls have been implemented and tested.
