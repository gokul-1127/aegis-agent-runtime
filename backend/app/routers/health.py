"""Liveness and dependency readiness endpoint."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from app.config import settings
from app.db import engine

router = APIRouter()

@router.get("/health")
async def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        if settings.redis_url:
            import redis
            redis.Redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1).ping()
        elif settings.app_env.lower() == "production":
            raise RuntimeError("Redis is required in production")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="A required dependency is unavailable") from exc
    return {"status":"ok", "app":settings.app_name, "version":settings.app_version, "environment":settings.app_env}
