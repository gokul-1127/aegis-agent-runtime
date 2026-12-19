"""Tenant-scoped task API endpoints."""
from __future__ import annotations
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.auth import get_current_context
from app.db import get_db
from app.engine.execution import ExecutionEngine, TaskNotFoundError, TaskNotExecutableError
from app.models.task import Task, TaskStatus
from app.config import settings
from app.providers.factory import create_provider
from app.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskResultResponse, validate_uuid

router = APIRouter()
_execution_engine: ExecutionEngine | None = None

def get_engine() -> ExecutionEngine:
    global _execution_engine
    if _execution_engine is None:
        _execution_engine = ExecutionEngine(provider=create_provider(settings))
    return _execution_engine

def _task_to_response(task: Task) -> TaskResponse:
    return TaskResponse.model_validate(task)

@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db), context: dict = Depends(get_current_context)) -> TaskResponse:
    task = Task(tenant_id=context["tenant_id"], name=payload.name, description=payload.description, input_payload=payload.input_payload, status=TaskStatus.PENDING.value)
    db.add(task); db.commit(); db.refresh(task)
    return _task_to_response(task)

@router.get("/tasks", response_model=TaskListResponse)
def list_tasks(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), status_filter: TaskStatus | None = Query(None, alias="status"), db: Session = Depends(get_db), context: dict = Depends(get_current_context)) -> TaskListResponse:
    query = select(Task).where(Task.tenant_id == context["tenant_id"]).order_by(Task.created_at.desc())
    if status_filter: query = query.where(Task.status == status_filter.value)
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    items = db.execute(query.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return TaskListResponse(items=[_task_to_response(t) for t in items], total=total, page=page, page_size=page_size, has_next=(page * page_size) < total)

def _valid_id(task_id: str) -> str:
    try: return validate_uuid(task_id)
    except ValueError as exc: raise HTTPException(status_code=400, detail=str(exc)) from exc

@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: str, db: Session = Depends(get_db), context: dict = Depends(get_current_context)) -> TaskResponse:
    task = db.execute(select(Task).where(Task.id == _valid_id(task_id), Task.tenant_id == context["tenant_id"])).scalar_one_or_none()
    if task is None: raise HTTPException(status_code=404, detail="Task not found")
    return _task_to_response(task)

@router.post("/tasks/{task_id}/execute", response_model=TaskResultResponse)
def execute_task(task_id: str, engine: ExecutionEngine = Depends(get_engine), context: dict = Depends(get_current_context)) -> TaskResultResponse:
    try: result = engine.execute_task(_valid_id(task_id), context["tenant_id"])
    except TaskNotFoundError as exc: raise HTTPException(status_code=404, detail="Task not found") from exc
    except TaskNotExecutableError as exc: raise HTTPException(status_code=400, detail=str(exc)) from exc
    with next(get_db()) as db:
        task = db.execute(select(Task).where(Task.id == result["task_id"], Task.tenant_id == context["tenant_id"])).scalar_one()
        return TaskResultResponse(id=task.id, name=task.name, status=task.status, output_payload=task.output_payload, error_message=task.error_message, started_at=task.started_at, completed_at=task.completed_at)

@router.post("/tasks/{task_id}/cancel", response_model=TaskResponse)
def cancel_task(task_id: str, engine: ExecutionEngine = Depends(get_engine), context: dict = Depends(get_current_context)) -> TaskResponse:
    try: engine.cancel_task(_valid_id(task_id), context["tenant_id"])
    except TaskNotFoundError as exc: raise HTTPException(status_code=404, detail="Task not found") from exc
    except TaskNotExecutableError as exc: raise HTTPException(status_code=400, detail=str(exc)) from exc
    with next(get_db()) as db:
        task = db.execute(select(Task).where(Task.id == _valid_id(task_id), Task.tenant_id == context["tenant_id"])).scalar_one()
        return _task_to_response(task)

@router.get("/tasks/{task_id}/result", response_model=TaskResultResponse)
def get_task_result(task_id: str, db: Session = Depends(get_db), context: dict = Depends(get_current_context)) -> TaskResultResponse:
    task = db.execute(select(Task).where(Task.id == _valid_id(task_id), Task.tenant_id == context["tenant_id"])).scalar_one_or_none()
    if task is None: raise HTTPException(status_code=404, detail="Task not found")
    return TaskResultResponse(id=task.id, name=task.name, status=task.status, output_payload=task.output_payload, error_message=task.error_message, started_at=task.started_at, completed_at=task.completed_at)
