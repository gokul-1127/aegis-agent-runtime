"""Tests for tenant-scoped dependency-aware workflow execution."""
import uuid
import pytest
from app.db import SessionLocal, init_db
from app.engine.orchestration import OrchestrationEngine, WorkflowNotExecutableError
from app.models.identity import Tenant
from app.models.orchestration import AuditEvent
from app.providers.mock import MockProvider

def tenant_id():
    init_db()
    value = str(uuid.uuid4())
    with SessionLocal() as db:
        db.add(Tenant(id=value, name="Test workspace", slug="test-" + value[:8]))
        db.commit()
    return value

def test_workflow_executes_in_order_and_passes_dependency_outputs():
    tid = tenant_id()
    provider = MockProvider()
    engine = OrchestrationEngine(provider)
    workflow = engine.create_workflow("Pipeline", None, [
        {"name": "first", "input_payload": {"value": 1}, "depends_on": []},
        {"name": "second", "input_payload": {"value": 2}, "depends_on": [0]},
    ], tid)
    result = engine.execute_workflow(workflow.id, tid)
    assert result.status == "COMPLETED"
    assert [step.status for step in result.steps] == ["COMPLETED", "COMPLETED"]
    assert provider.call_count == 2
    assert provider.last_input["dependency_outputs"]["0"]["completed"] is True

def test_failed_step_blocks_dependants_but_attempts_independent_steps():
    tid = tenant_id()
    provider = MockProvider(fail=True, failure_message="expected test failure")
    engine = OrchestrationEngine(provider)
    workflow = engine.create_workflow("Failure pipeline", None, [
        {"name": "first", "input_payload": {}, "depends_on": []},
        {"name": "blocked", "input_payload": {}, "depends_on": [0]},
        {"name": "independent", "input_payload": {}, "depends_on": []},
    ], tid)
    result = engine.execute_workflow(workflow.id, tid)
    assert result.status == "FAILED"
    assert [step.status for step in result.steps] == ["FAILED", "BLOCKED", "FAILED"]

def test_workflow_writes_tenant_scoped_audit_events():
    tid = tenant_id()
    engine = OrchestrationEngine(MockProvider())
    workflow = engine.create_workflow("Audited", None, [{"name": "one", "input_payload": {}, "depends_on": []}], tid)
    engine.execute_workflow(workflow.id, tid)
    with SessionLocal() as db:
        events = db.query(AuditEvent).filter_by(tenant_id=tid, entity_type="workflow", entity_id=workflow.id).all()
        actions = {event.action for event in events}
    assert {"workflow.created", "workflow.started", "workflow.completed"} <= actions

def test_workflow_cannot_execute_twice():
    tid = tenant_id()
    engine = OrchestrationEngine(MockProvider())
    workflow = engine.create_workflow("Single run", None, [{"name": "one", "input_payload": {}, "depends_on": []}], tid)
    engine.execute_workflow(workflow.id, tid)
    with pytest.raises(WorkflowNotExecutableError):
        engine.execute_workflow(workflow.id, tid)

def test_cross_tenant_workflow_execution_is_hidden():
    tid = tenant_id()
    other = tenant_id()
    engine = OrchestrationEngine(MockProvider())
    workflow = engine.create_workflow("Private", None, [{"name": "one", "input_payload": {}, "depends_on": []}], tid)
    from app.engine.orchestration import WorkflowNotFoundError
    with pytest.raises(WorkflowNotFoundError):
        engine.execute_workflow(workflow.id, other)
