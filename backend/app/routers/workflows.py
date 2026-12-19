"""Workflow orchestration and audit API."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.engine.orchestration import (
    OrchestrationEngine, WorkflowNotExecutableError, WorkflowNotFoundError,
)
from app.models.orchestration import AuditEvent, Workflow
from app.providers.factory import create_provider
from app.schemas.orchestration import (
    AuditEventResponse, WorkflowCreate, WorkflowResponse,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


def get_orchestration_engine() -> OrchestrationEngine:
    return OrchestrationEngine(provider=create_provider())


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    engine = get_orchestration_engine()
    try:
        workflow = engine.create_workflow(
            payload.name, payload.description,
            [step.model_dump() for step in payload.steps],
        )
        return workflow
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    workflow = db.execute(
        select(Workflow).where(Workflow.id == workflow_id)
    ).scalar_one_or_none()
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


@router.post("/{workflow_id}/execute", response_model=WorkflowResponse)
def execute_workflow(workflow_id: str):
    try:
        return get_orchestration_engine().execute_workflow(workflow_id)
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkflowNotExecutableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{workflow_id}/audit", response_model=list[AuditEventResponse])
def get_workflow_audit(workflow_id: str, db: Session = Depends(get_db)):
    exists = db.execute(
        select(Workflow.id).where(Workflow.id == workflow_id)
    ).scalar_one_or_none()
    if exists is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    events = db.execute(
        select(AuditEvent).where(
            ((AuditEvent.entity_type == "workflow") & (AuditEvent.entity_id == workflow_id))
            | ((AuditEvent.entity_type == "workflow_step") & (
                AuditEvent.entity_id.in_(
                    select(WorkflowStep.id).where(WorkflowStep.workflow_id == workflow_id)
                )
            ))
        ).order_by(AuditEvent.created_at, AuditEvent.id)
    ).scalars().all()
    return events


from app.models.orchestration import WorkflowStep
