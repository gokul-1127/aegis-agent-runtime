"""Tests for optional API-key protection on mutating routes."""
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_mutating_api_route_requires_configured_api_key():
    previous = settings.api_key
    settings.api_key = "test-secret"
    try:
        client = TestClient(app)
        denied = client.post("/api/v1/tasks", json={"name": "Protected"})
        assert denied.status_code == 401
        allowed = client.post(
            "/api/v1/tasks",
            json={"name": "Protected"},
            headers={"X-API-Key": "test-secret"},
        )
        assert allowed.status_code == 201
    finally:
        settings.api_key = previous


def test_health_route_remains_public_when_api_key_is_configured():
    previous = settings.api_key
    settings.api_key = "test-secret"
    try:
        response = TestClient(app).get("/api/v1/health")
        assert response.status_code == 200
    finally:
        settings.api_key = previous


def test_api_rate_limit_returns_429_and_retry_after():
    from app.security import reset_rate_limits

    previous_limit = settings.rate_limit_requests
    previous_window = settings.rate_limit_window_seconds
    settings.rate_limit_requests = 1
    settings.rate_limit_window_seconds = 60
    reset_rate_limits()
    try:
        client = TestClient(app)
        first = client.get("/api/v1/health")
        second = client.get("/api/v1/health")
        assert first.status_code == 200
        assert second.status_code == 429
        assert int(second.headers["Retry-After"]) >= 1
    finally:
        settings.rate_limit_requests = previous_limit
        settings.rate_limit_window_seconds = previous_window
        reset_rate_limits()
