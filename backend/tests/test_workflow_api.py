"""HTTP integration tests for workflow creation, execution, and audit APIs."""
from fastapi.testclient import TestClient

from app.main import app


def test_workflow_api_create_execute_and_audit():
    client = TestClient(app)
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
    client = TestClient(app)
    response = client.post("/api/v1/workflows", json={
        "name": "Invalid pipeline",
        "steps": [
            {"name": "first", "input_payload": {}, "depends_on": [0]}
        ],
    })
    assert response.status_code == 422
