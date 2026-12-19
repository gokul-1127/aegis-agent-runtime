"""Tests for dependency-aware workflow execution."""
from app.db import SessionLocal, init_db
from app.engine.orchestration import OrchestrationEngine, WorkflowNotExecutableError
from app.models.orchestration import AuditEvent
from app.providers.mock import MockProvider
import pytest


def test_workflow_executes_in_order_and_passes_dependency_outputs():
    init_db()
    provider = MockProvider()
    engine = OrchestrationEngine(provider)
    workflow = engine.create_workflow("Pipeline", None, [
        {"name": "first", "input_payload": {"value": 1}, "depends_on": []},
        {"name": "second", "input_payload": {"value": 2}, "depends_on": [0]},
    ])
    result = engine.execute_workflow(workflow.id)
    assert result.status == "COMPLETED"
    assert [step.status for step in result.steps] == ["COMPLETED", "COMPLETED"]
    assert provider.call_count == 2
    assert provider.last_input["dependency_outputs"]["0"]["completed"] is True


def test_failed_step_blocks_dependants_but_attempts_independent_steps():
    init_db()
    provider = MockProvider(fail=True, failure_message="expected test failure")
    engine = OrchestrationEngine(provider)
    workflow = engine.create_workflow("Failure pipeline", None, [
        {"name": "first", "input_payload": {}, "depends_on": []},
        {"name": "blocked", "input_payload": {}, "depends_on": [0]},
        {"name": "independent", "input_payload": {}, "depends_on": []},
    ])
    result = engine.execute_workflow(workflow.id)
    assert result.status == "FAILED"
    assert [step.status for step in result.steps] == ["FAILED", "BLOCKED", "FAILED"]


def test_workflow_writes_audit_events():
    init_db()
    engine = OrchestrationEngine(MockProvider())
    workflow = engine.create_workflow(
        "Audited", None, [{"name": "one", "input_payload": {}, "depends_on": []}]
    )
    engine.execute_workflow(workflow.id)
    with SessionLocal() as db:
        events = db.query(AuditEvent).filter_by(
            entity_type="workflow", entity_id=workflow.id
        ).all()
        actions = {event.action for event in events}
    assert {"workflow.created", "workflow.started", "workflow.completed"} <= actions


def test_workflow_cannot_execute_twice():
    init_db()
    engine = OrchestrationEngine(MockProvider())
    workflow = engine.create_workflow(
        "Single run", None, [{"name": "one", "input_payload": {}, "depends_on": []}]
    )
    engine.execute_workflow(workflow.id)
    with pytest.raises(WorkflowNotExecutableError):
        engine.execute_workflow(workflow.id)
