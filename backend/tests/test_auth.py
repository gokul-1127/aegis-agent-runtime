"""Authentication and tenant membership regression tests."""
import uuid
from fastapi.testclient import TestClient
from app.config import settings
from app.main import app

def test_register_login_and_tenant_membership():
    previous = settings.secret_key
    settings.secret_key = "test-secret-key-that-is-long-enough-123456"
    try:
        client = TestClient(app)
        email = f"{uuid.uuid4().hex}@example.test"
        registered = client.post("/api/v1/auth/register", json={
            "email": email, "password": "correct-horse-battery-staple",
            "full_name": "Test Owner", "organization_name": "Alpha Workspace"
        })
        assert registered.status_code == 201
        token = registered.json()["access_token"]
        assert registered.json()["role"] == "OWNER"
        profile = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert profile.status_code == 200
        assert profile.json()["email"] == email
        tenants = client.get("/api/v1/auth/tenants", headers={"Authorization": f"Bearer {token}"})
        assert tenants.status_code == 200
        assert len(tenants.json()) == 1
        login = client.post("/api/v1/auth/login", json={
            "email": email, "password": "correct-horse-battery-staple"
        })
        assert login.status_code == 200
        assert login.json()["tenant_id"] == registered.json()["tenant_id"]
    finally:
        settings.secret_key = previous

def test_auth_rejects_invalid_credentials():
    previous = settings.secret_key
    settings.secret_key = "test-secret-key-that-is-long-enough-123456"
    try:
        response = TestClient(app).post("/api/v1/auth/login", json={
            "email": "missing@example.test", "password": "not-a-real-password"
        })
        assert response.status_code == 401
    finally:
        settings.secret_key = previous

def test_auth_me_requires_bearer_token():
    response = TestClient(app).get("/api/v1/auth/me")
    assert response.status_code == 401
