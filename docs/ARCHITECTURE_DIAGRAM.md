# AEGIS System Architecture

This diagram reflects the currently documented Phase 2 implementation. It does not imply that a production LLM provider or complete frontend dashboard is already available.

```mermaid
flowchart TD
    Client[API Client] --> API[FastAPI REST API]
    API --> Schemas[Pydantic Request and Response Schemas]
    Schemas --> Router[Task Routers]
    Router --> Engine[Execution Engine]
    Engine --> Model[Task Model and State]
    Engine --> Provider[Provider Interface]
    Provider --> Mock[MockProvider]
    Engine --> DB[(SQLite Development Database)]
    Tests[pytest Test Suite] -. validates .-> Engine
    Tests -. validates .-> Provider
    Tests -. validates .-> API
```

## Main responsibilities

| Component | Responsibility |
|---|---|
| FastAPI API | Exposes health and task endpoints |
| Pydantic schemas | Validates incoming requests and structures responses |
| Task routers | Handle task API operations |
| Execution engine | Coordinates task execution and cancellation |
| Task model | Stores task payload, status, and timestamps |
| Provider interface | Keeps execution logic independent of a specific model vendor |
| MockProvider | Supplies deterministic development/test behaviour |
| SQLite | Lightweight local development persistence |
| pytest | Exercises models, providers, execution logic, and API behaviour |

## Task lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> RUNNING: execute
    RUNNING --> COMPLETED: success
    RUNNING --> FAILED: error
    PENDING --> CANCELLED: cancel
```

## Current limitations

- The documented provider implementation is MockProvider; real LLM integration remains on the roadmap.
- The frontend is a Next.js application directory, while the architecture/status documents identify the dashboard as planned work.
- SQLite is used for development; PostgreSQL migration is a future step.
