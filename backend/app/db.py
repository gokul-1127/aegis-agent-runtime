"""Database setup using SQLAlchemy 2.x."""
from __future__ import annotations
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from app.config import settings

def _make_engine():
    url=settings.database_url
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread":False}, poolclass=StaticPool)
    return create_engine(url, pool_pre_ping=True, pool_recycle=1800)

engine=_make_engine()
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db() -> Session:
    db=SessionLocal()
    try: yield db
    finally: db.close()

def init_db() -> None:
    """Create tables only for local development and tests; production uses Alembic."""
    if settings.app_env.lower() == "production":
        return
    Base.metadata.create_all(bind=engine)
