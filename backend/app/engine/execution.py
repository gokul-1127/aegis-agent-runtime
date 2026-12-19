"""Tenant-scoped task execution engine."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import Base, engine
from app.models.task import Task, TaskStatus
from app.providers.provider import BaseProvider, ProviderError, ProviderTimeoutError, ProviderResult
from app.providers.mock import MockProvider

class TaskNotFoundError(ValueError): pass
class TaskNotExecutableError(ValueError): pass

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

class ExecutionEngine:
    def __init__(self, provider: Optional[BaseProvider] = None) -> None:
        self.provider = provider or MockProvider()
    def create_tables(self) -> None:
        Base.metadata.create_all(bind=engine)
    def execute_task(self, task_id: str, tenant_id: str) -> dict[str, Any]:
        with Session(engine) as session:
            task = session.execute(select(Task).where(Task.id == task_id, Task.tenant_id == tenant_id).with_for_update()).scalar_one_or_none()
            if task is None: raise TaskNotFoundError(f"Task not found: {task_id}")
            if task.status != TaskStatus.PENDING.value: raise TaskNotExecutableError(f"Task {task_id} cannot be executed (status: {task.status})")
            task.status, task.started_at, task.updated_at = TaskStatus.RUNNING.value, _utcnow(), _utcnow()
            session.commit()
            try:
                result: ProviderResult = self.provider.execute(task.input_payload or {})
                if result.success: return self._mark_completed(session, task, result)
                return self._mark_failed(session, task, result.error or "Unknown provider failure", task.started_at)
            except ProviderTimeoutError:
                return self._mark_failed(session, task, "Execution timed out", task.started_at)
            except ProviderError as exc:
                return self._mark_failed(session, task, f"Provider error: {exc}", task.started_at)
            except Exception as exc:
                return self._mark_failed(session, task, f"Unexpected error: {exc}", task.started_at)
    def _mark_completed(self, session: Session, task: Task, result: ProviderResult) -> dict[str, Any]:
        completed_at = _utcnow()
        task.status, task.output_payload, task.error_message = TaskStatus.COMPLETED.value, result.output, None
        task.completed_at = task.updated_at = completed_at
        session.commit()
        return {"task_id": task.id, "status": task.status, "output": task.output_payload, "error": None, "duration_ms": result.duration_ms, "started_at": task.started_at.isoformat() if task.started_at else None, "completed_at": completed_at.isoformat()}
    def _mark_failed(self, session: Session, task: Task, error_message: str, started_at: Optional[datetime] = None) -> dict[str, Any]:
        completed_at = _utcnow()
        task.status, task.output_payload, task.error_message = TaskStatus.FAILED.value, None, error_message
        task.completed_at = task.updated_at = completed_at
        session.commit()
        return {"task_id": task.id, "status": task.status, "output": None, "error": error_message, "duration_ms": 0.0, "started_at": started_at.isoformat() if started_at else None, "completed_at": completed_at.isoformat()}
    def cancel_task(self, task_id: str, tenant_id: str) -> dict[str, Any]:
        with Session(engine) as session:
            task = session.execute(select(Task).where(Task.id == task_id, Task.tenant_id == tenant_id).with_for_update()).scalar_one_or_none()
            if task is None: raise TaskNotFoundError(f"Task not found: {task_id}")
            if task.status != TaskStatus.PENDING.value: raise TaskNotExecutableError(f"Task {task_id} cannot be cancelled (status: {task.status})")
            task.status, task.updated_at = TaskStatus.CANCELLED.value, _utcnow()
            session.commit()
            return {"task_id": task.id, "status": task.status, "message": "Task cancelled successfully"}
