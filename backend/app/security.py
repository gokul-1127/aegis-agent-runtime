"""Small API-key guard for non-read-only API operations."""
import hmac

from fastapi import Request
from fastapi.responses import JSONResponse

from app.config import settings


async def api_key_guard(request: Request, call_next):
    """Require X-API-Key for mutating API requests when API_KEY is configured."""
    path = request.url.path
    protected = (
        path.startswith(settings.api_v1_prefix + "/")
        and path != settings.api_v1_prefix + "/health"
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
