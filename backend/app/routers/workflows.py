"""Tenant-scoped workflow orchestration and audit API."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.auth import get_current_context
from app.db import get_db
from app.engine.orchestration import OrchestrationEngine, WorkflowNotExecutableError, WorkflowNotFoundError
from app.models.orchestration import AuditEvent, Workflow, WorkflowStep
from app.providers.factory import create_provider
from app.schemas.orchestration import AuditEventResponse, WorkflowCreate, WorkflowResponse

router = APIRouter(prefix="/workflows", tags=["workflows"])

def get_orchestration_engine() -> OrchestrationEngine:
    return OrchestrationEngine(provider=create_provider())

@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, context: dict = Depends(get_current_context)):
    return get_orchestration_engine().create_workflow(payload.name, payload.description, [step.model_dump() for step in payload.steps], context["tenant_id"])

@router.get("", response_model=list[WorkflowResponse])
def list_workflows(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db), context: dict = Depends(get_current_context)):
    return db.execute(select(Workflow).options(selectinload(Workflow.steps)).where(Workflow.tenant_id == context["tenant_id"]).order_by(Workflow.created_at.desc()).limit(limit)).scalars().unique().all()

@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: str, db: Session = Depends(get_db), context: dict = Depends(get_current_context)):
    workflow = db.execute(select(Workflow).options(selectinload(Workflow.steps)).where(Workflow.id == workflow_id, Workflow.tenant_id == context["tenant_id"])).scalar_one_or_none()
    if workflow is None: raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow

@router.post("/{workflow_id}/execute", response_model=WorkflowResponse)
def execute_workflow(workflow_id: str, context: dict = Depends(get_current_context)):
    try: return get_orchestration_engine().execute_workflow(workflow_id, context["tenant_id"])
    except WorkflowNotFoundError as exc: raise HTTPException(status_code=404, detail="Workflow not found") from exc
    except WorkflowNotExecutableError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc

@router.get("/{workflow_id}/audit", response_model=list[AuditEventResponse])
def get_workflow_audit(workflow_id: str, db: Session = Depends(get_db), context: dict = Depends(get_current_context)):
    tenant_id = context["tenant_id"]
    exists = db.execute(select(Workflow.id).where(Workflow.id == workflow_id, Workflow.tenant_id == tenant_id)).scalar_one_or_none()
    if exists is None: raise HTTPException(status_code=404, detail="Workflow not found")
    step_ids = select(WorkflowStep.id).where(WorkflowStep.workflow_id == workflow_id, WorkflowStep.tenant_id == tenant_id)
    return db.execute(select(AuditEvent).where(AuditEvent.tenant_id == tenant_id, ((AuditEvent.entity_type == "workflow") & (AuditEvent.entity_id == workflow_id)) | ((AuditEvent.entity_type == "workflow_step") & AuditEvent.entity_id.in_(step_ids))).order_by(AuditEvent.created_at, AuditEvent.id)).scalars().all()
