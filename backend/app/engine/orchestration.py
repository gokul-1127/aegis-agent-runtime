"""Sequential dependency-aware workflow orchestration."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import SessionLocal
from app.models.orchestration import AuditEvent, Workflow, WorkflowStep
from app.providers.provider import BaseProvider, ProviderError, ProviderResult


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WorkflowNotFoundError(ValueError):
    pass


class WorkflowNotExecutableError(ValueError):
    pass


class OrchestrationEngine:
    """Runs workflow steps in declared dependency order.

    Steps are intentionally sequential in this first implementation. Dependencies
    are validated at creation time and a failed prerequisite blocks its dependants.
    """

    def __init__(self, provider: BaseProvider, session_factory=SessionLocal):
        self.provider = provider
        self.session_factory = session_factory

    def create_workflow(self, name: str, description: str | None, steps: list[dict[str, Any]]) -> Workflow:
        with self.session_factory() as db:
            workflow = Workflow(name=name, description=description)
            for position, item in enumerate(steps):
                workflow.steps.append(WorkflowStep(
                    position=position,
                    name=item["name"],
                    input_payload=item.get("input_payload") or {},
                    depends_on=item.get("depends_on") or [],
                ))
            db.add(workflow)
            db.flush()
            db.add(AuditEvent(
                action="workflow.created", entity_type="workflow",
                entity_id=workflow.id, details={"step_count": len(steps)}
            ))
            db.commit()
            return db.execute(
                select(Workflow).options(selectinload(Workflow.steps)).where(Workflow.id == workflow.id)
            ).scalar_one()

    def execute_workflow(self, workflow_id: str) -> Workflow:
        with self.session_factory() as db:
            workflow = db.execute(
                select(Workflow).where(Workflow.id == workflow_id)
            ).scalar_one_or_none()
            if workflow is None:
                raise WorkflowNotFoundError(f"Workflow not found: {workflow_id}")
            if workflow.status != "PENDING":
                raise WorkflowNotExecutableError(
                    f"Workflow cannot execute from status {workflow.status}"
                )

            workflow.status = "RUNNING"
            workflow.started_at = utcnow()
            db.add(AuditEvent(
                action="workflow.started", entity_type="workflow",
                entity_id=workflow.id, details={}
            ))
            db.commit()

            completed_positions: set[int] = set()
            failed = False
            for step in workflow.steps:
                if any(dep not in completed_positions for dep in step.depends_on):
                    step.status = "BLOCKED"
                    step.error_message = "A prerequisite step did not complete successfully"
                    step.completed_at = utcnow()
                    db.add(AuditEvent(
                        action="workflow.step_blocked", entity_type="workflow_step",
                        entity_id=step.id, details={"position": step.position}
                    ))
                    db.commit()
                    failed = True
                    continue

                step.status = "RUNNING"
                step.started_at = utcnow()
                db.add(AuditEvent(
                    action="workflow.step_started", entity_type="workflow_step",
                    entity_id=step.id, details={"position": step.position}
                ))
                db.commit()

                payload = dict(step.input_payload or {})
                payload["dependency_outputs"] = {
                    str(dep): workflow.steps[dep].output_payload for dep in step.depends_on
                }
                try:
                    result: ProviderResult = self.provider.execute(payload)
                    if not result.success:
                        raise ProviderError(result.error or "Provider execution failed")
                    step.status = "COMPLETED"
                    step.output_payload = result.output or {}
                    completed_positions.add(step.position)
                    action = "workflow.step_completed"
                    details = {"position": step.position, "duration_ms": result.duration_ms}
                except Exception as exc:
                    step.status = "FAILED"
                    step.error_message = str(exc)
                    failed = True
                    action = "workflow.step_failed"
                    details = {"position": step.position, "error": str(exc)}

                step.completed_at = utcnow()
                db.add(AuditEvent(
                    action=action, entity_type="workflow_step",
                    entity_id=step.id, details=details
                ))
                db.commit()

            workflow.status = "FAILED" if failed else "COMPLETED"
            workflow.completed_at = utcnow()
            db.add(AuditEvent(
                action="workflow.failed" if failed else "workflow.completed",
                entity_type="workflow", entity_id=workflow.id,
                details={"completed_steps": len(completed_positions), "total_steps": len(workflow.steps)}
            ))
            db.commit()
            return db.execute(
                select(Workflow).options(selectinload(Workflow.steps)).where(Workflow.id == workflow.id)
            ).scalar_one()
