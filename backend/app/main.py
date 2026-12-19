"""AEGIS FastAPI application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db import init_db
from app.models import identity as _identity_models  # noqa: F401
from app.models import orchestration as _orchestration_models  # noqa: F401
from app.models import task as _task_models  # noqa: F401
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.tasks import router as tasks_router
from app.routers.workflows import router as workflows_router
from app.security import api_key_guard, api_rate_limit_guard

@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.app_env.lower() == "production" and settings.llm_provider.strip().lower() == "mock":
        raise RuntimeError("The mock provider is disabled in production; configure a real provider")
    init_db()
    yield

app = FastAPI(title=settings.app_name, version=settings.app_version, debug=settings.debug, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "Authorization", "X-API-Key"])
app.middleware("http")(api_key_guard)
app.middleware("http")(api_rate_limit_guard)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(tasks_router, prefix=settings.api_v1_prefix)
app.include_router(workflows_router, prefix=settings.api_v1_prefix)

@app.get("/")
async def root():
    return {"app": settings.app_name, "version": settings.app_version,
            "docs": "/docs", "health": f"{settings.api_v1_prefix}/health"}
