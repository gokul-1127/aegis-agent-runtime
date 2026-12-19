"""API-key enforcement and Redis-backed shared rate limiting."""
import hmac
import threading
import time
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse
from app.config import settings

_rate_lock = threading.Lock()
_rate_events: dict[str, deque[float]] = defaultdict(deque)
_redis_client = None

def reset_rate_limits() -> None:
    with _rate_lock:
        _rate_events.clear()
    if _redis_client is not None:
        try: _redis_client.flushdb()
        except Exception: pass

async def api_key_guard(request: Request, call_next):
    path = request.url.path
    protected = path.startswith(settings.api_v1_prefix + "/") and path not in {
        settings.api_v1_prefix + "/health"
    } and not path.startswith(settings.api_v1_prefix + "/auth/") and request.method in {"POST","PUT","PATCH","DELETE"}
    if protected and settings.api_key:
        supplied = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(supplied, settings.api_key):
            return JSONResponse(status_code=401, content={"detail":"A valid X-API-Key header is required"})
    return await call_next(request)

async def api_rate_limit_guard(request: Request, call_next):
    path = request.url.path
    if not path.startswith(settings.api_v1_prefix + "/"):
        return await call_next(request)
    limit, window = max(1, settings.rate_limit_requests), max(1, settings.rate_limit_window_seconds)
    host = request.client.host if request.client else "unknown"
    key = f"aegis:ratelimit:{host}:{path}"
    now = time.monotonic()
    if settings.redis_url:
        global _redis_client
        try:
            if _redis_client is None:
                import redis
                _redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)
            count = _redis_client.incr(key)
            if count == 1: _redis_client.expire(key, window)
            ttl = _redis_client.ttl(key)
            if count > limit:
                return JSONResponse(status_code=429, content={"detail":"API request rate limit exceeded"}, headers={"Retry-After":str(max(1,ttl))})
        except Exception:
            if settings.app_env.lower() == "production":
                return JSONResponse(status_code=503, content={"detail":"Rate limiting service unavailable"})
            # Local development may continue with the process-local fallback.
            with _rate_lock:
                events = _rate_events[key]
                while events and events[0] <= now-window: events.popleft()
                if len(events) >= limit:
                    return JSONResponse(status_code=429, content={"detail":"API request rate limit exceeded"}, headers={"Retry-After":str(max(1,int(window-(now-events[0]))))})
                events.append(now)
    else:
        if settings.app_env.lower() == "production":
            return JSONResponse(status_code=503, content={"detail":"Redis rate limiting must be configured"})
        with _rate_lock:
            events = _rate_events[key]
            while events and events[0] <= now-window: events.popleft()
            if len(events) >= limit:
                return JSONResponse(status_code=429, content={"detail":"API request rate limit exceeded"}, headers={"Retry-After":str(max(1,int(window-(now-events[0]))))})
            events.append(now)
    return await call_next(request)
