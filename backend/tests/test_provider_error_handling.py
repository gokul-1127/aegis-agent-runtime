"""Regression tests for provider error handling in ExecutionEngine."""
from __future__ import annotations

from app.db import SessionLocal, init_db
from app.engine.execution import ExecutionEngine
from app.models.task import Task, TaskStatus
from app.providers.provider import ProviderError


class RaisingProvider:
    """Provider test double that raises a configured exception."""

    name = "raising-test-provider"

    def __init__(self, error: Exception) -> None:
        self.error = error

    def execute(self, task_input: dict) -> None:
        raise self.error


def _create_pending_task() -> str:
    init_db()
    with SessionLocal() as db:
        task = Task(name="Provider Error Regression", input_payload={"prompt": "test"})
        db.add(task)
        db.commit()
        db.refresh(task)
        return task.id


def test_provider_error_marks_task_failed():
    """A known provider error should persist FAILED state and its message."""
    task_id = _create_pending_task()
    engine = ExecutionEngine(
        provider=RaisingProvider(ProviderError("provider unavailable"))
    )

    result = engine.execute_task(task_id)

    assert result["status"] == TaskStatus.FAILED.value
    assert result["output"] is None
    assert "provider unavailable" in result["error"]

    with SessionLocal() as db:
        task = db.get(Task, task_id)
        assert task is not None
        assert task.status == TaskStatus.FAILED.value
        assert task.error_message == "Provider error: provider unavailable"
        assert task.completed_at is not None


def test_unexpected_provider_error_marks_task_failed():
    """Unexpected provider exceptions should fail the task, not leave it RUNNING."""
    task_id = _create_pending_task()
    engine = ExecutionEngine(
        provider=RaisingProvider(RuntimeError("unexpected adapter failure"))
    )

    result = engine.execute_task(task_id)

    assert result["status"] == TaskStatus.FAILED.value
    assert result["output"] is None
    assert "unexpected adapter failure" in result["error"]

    with SessionLocal() as db:
        task = db.get(Task, task_id)
        assert task is not None
        assert task.status == TaskStatus.FAILED.value
        assert task.completed_at is not None
