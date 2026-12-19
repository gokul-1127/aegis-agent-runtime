"""Tests for API-key and bearer-token protection on mutating routes."""
import uuid
from fastapi.testclient import TestClient
from app.config import settings
from app.main import app

def test_mutating_api_route_requires_api_key_and_user_token():
    previous_key, previous_secret = settings.api_key, settings.secret_key
    settings.api_key = "test-secret"
    settings.secret_key = "test-secret-key-that-is-at-least-32-characters-long"
    try:
        client = TestClient(app)
        denied = client.post("/api/v1/tasks", json={"name": "Protected"})
        assert denied.status_code == 401
        no_bearer = client.post("/api/v1/tasks", json={"name": "Protected"}, headers={"X-API-Key": "test-secret"})
        assert no_bearer.status_code == 401
        registered = client.post("/api/v1/auth/register", json={
            "email": f"security-{uuid.uuid4().hex}@example.com",
            "password": "Correct-Horse-Battery-42",
            "full_name": "Security Test",
            "organization_name": "Security Workspace",
        })
        assert registered.status_code == 201, registered.text
        allowed = client.post("/api/v1/tasks", json={"name": "Protected"}, headers={
            "X-API-Key": "test-secret",
            "Authorization": "Bearer " + registered.json()["access_token"],
        })
        assert allowed.status_code == 201
    finally:
        settings.api_key, settings.secret_key = previous_key, previous_secret

def test_health_route_remains_public_when_api_key_is_configured():
    previous = settings.api_key
    settings.api_key = "test-secret"
    try:
        assert TestClient(app).get("/api/v1/health").status_code == 200
    finally:
        settings.api_key = previous

def test_api_rate_limit_returns_429_and_retry_after():
    from app.security import reset_rate_limits
    previous_limit, previous_window = settings.rate_limit_requests, settings.rate_limit_window_seconds
    settings.rate_limit_requests, settings.rate_limit_window_seconds = 1, 60
    reset_rate_limits()
    try:
        client = TestClient(app)
        first = client.get("/api/v1/health")
        second = client.get("/api/v1/health")
        assert first.status_code == 200
        assert second.status_code == 429
        assert int(second.headers["Retry-After"]) >= 1
    finally:
        settings.rate_limit_requests, settings.rate_limit_window_seconds = previous_limit, previous_window
        reset_rate_limits()
