"""API-key enforcement and a small single-process API rate limiter.

The in-memory limiter is intended for local/single-worker deployments only.
Use a shared gateway or Redis-backed limiter for multi-worker production.
"""
import hmac
import threading
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

from app.config import settings

_rate_lock = threading.Lock()
_rate_events: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear limiter state; exposed for deterministic tests and local resets."""
    with _rate_lock:
        _rate_events.clear()


async def api_key_guard(request: Request, call_next):
    """Require X-API-Key for mutating API requests when API_KEY is configured."""
    path = request.url.path
    protected = (
        path.startswith(settings.api_v1_prefix + "/")
        and path != settings.api_v1_prefix + "/health"
        and not path.startswith(settings.api_v1_prefix + "/auth/")
        and request.method in {"POST", "PUT", "PATCH", "DELETE"}
    )
    if protected and settings.api_key:
        supplied = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(supplied, settings.api_key):
            return JSONResponse(
                status_code=401,
                content={"detail": "A valid X-API-Key header is required"},
            )
    return await call_next(request)


async def api_rate_limit_guard(request: Request, call_next):
    """Apply a per-client sliding-window limit to versioned API routes."""
    path = request.url.path
    if not path.startswith(settings.api_v1_prefix + "/"):
        return await call_next(request)

    limit = max(1, settings.rate_limit_requests)
    window = max(1, settings.rate_limit_window_seconds)
    client_host = request.client.host if request.client else "unknown"
    key = f"{client_host}:{path}"
    now = time.monotonic()

    with _rate_lock:
        events = _rate_events[key]
        while events and events[0] <= now - window:
            events.popleft()
        if len(events) >= limit:
            retry_after = max(1, int(window - (now - events[0])))
            return JSONResponse(
                status_code=429,
                content={"detail": "API request rate limit exceeded"},
                headers={"Retry-After": str(retry_after)},
            )
        events.append(now)

    return await call_next(request)
