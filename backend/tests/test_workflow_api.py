"""HTTP integration tests for workflow creation, execution, and audit APIs."""
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
import uuid

def make_client():
    settings.secret_key = "test-secret-key-that-is-at-least-32-characters-long"
    client = TestClient(app)
    response = client.post("/api/v1/auth/register", json={"email": f"wf-{uuid.uuid4().hex}@example.com", "password": "Correct-Horse-Battery-42", "full_name": "Workflow Test", "organization_name": "Workflow Workspace"})
    assert response.status_code == 201, response.text
    client.headers.update({"Authorization": "Bearer " + response.json()["access_token"]})
    return client


def test_workflow_api_create_execute_and_audit():
    client = make_client()
    created = client.post("/api/v1/workflows", json={
        "name": "API pipeline",
        "description": "integration test",
        "steps": [
            {"name": "prepare", "input_payload": {"value": 1}, "depends_on": []},
            {"name": "finish", "input_payload": {"value": 2}, "depends_on": [0]},
        ],
    })
    assert created.status_code == 201
    workflow = created.json()
    workflow_id = workflow["id"]
    listed = client.get("/api/v1/workflows")
    assert listed.status_code == 200
    assert any(item["id"] == workflow_id for item in listed.json())
    assert workflow["status"] == "PENDING"
    assert len(workflow["steps"]) == 2

    executed = client.post(f"/api/v1/workflows/{workflow_id}/execute")
    assert executed.status_code == 200
    assert executed.json()["status"] == "COMPLETED"
    assert [step["status"] for step in executed.json()["steps"]] == [
        "COMPLETED", "COMPLETED"
    ]

    audit = client.get(f"/api/v1/workflows/{workflow_id}/audit")
    assert audit.status_code == 200
    actions = {event["action"] for event in audit.json()}
    assert "workflow.created" in actions
    assert "workflow.completed" in actions


def test_workflow_api_rejects_forward_or_self_dependencies():
    client = make_client()
    response = client.post("/api/v1/workflows", json={
        "name": "Invalid pipeline",
        "steps": [
            {"name": "first", "input_payload": {}, "depends_on": [0]}
        ],
    })
    assert response.status_code == 422


def test_workflow_and_audit_are_isolated_between_workspaces():
    owner = make_client()
    other = make_client()
    created = owner.post("/api/v1/workflows", json={
        "name": "Private pipeline",
        "steps": [{"name": "private step", "input_payload": {}, "depends_on": []}],
    })
    assert created.status_code == 201, created.text
    workflow_id = created.json()["id"]
    assert other.get(f"/api/v1/workflows/{workflow_id}").status_code == 404
    assert other.post(f"/api/v1/workflows/{workflow_id}/execute").status_code == 404
    assert other.get(f"/api/v1/workflows/{workflow_id}/audit").status_code == 404
    assert all(item["id"] != workflow_id for item in other.get("/api/v1/workflows").json())
