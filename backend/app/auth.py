"""JWT authentication and tenant membership authorization."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Annotated
import re
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.db import get_db
from app.models.identity import Membership, Tenant, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Password must contain 12 to 128 characters")
    return _hasher.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False

def issue_access_token(user: User, tenant_id: str, role: str) -> str:
    if not settings.secret_key or len(settings.secret_key) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be configured with at least 32 characters")
    now = datetime.now(timezone.utc)
    payload = {"sub": user.id, "tid": tenant_id, "role": role, "iat": now,
               "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
               "iss": "aegis-api", "aud": "aegis-dashboard"}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")

def get_current_context(token: Annotated[str, Depends(oauth2_scheme)],
                        db: Session = Depends(get_db)) -> dict:
    unauthorized = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                  detail="Invalid or expired access token",
                                  headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, settings.secret_key, algorithms=["HS256"],
                            issuer="aegis-api", audience="aegis-dashboard")
        user_id, tenant_id = claims["sub"], claims["tid"]
    except (jwt.PyJWTError, KeyError, TypeError):
        raise unauthorized
    user = db.execute(select(User).where(User.id == user_id, User.is_active.is_(True))).scalar_one_or_none()
    membership = db.execute(select(Membership).where(
        Membership.user_id == user_id, Membership.tenant_id == tenant_id)).scalar_one_or_none()
    tenant = db.execute(select(Tenant).where(Tenant.id == tenant_id, Tenant.status == "ACTIVE")).scalar_one_or_none()
    if not user or not membership or not tenant:
        raise unauthorized
    return {"user": user, "tenant_id": tenant_id, "role": membership.role}

def require_roles(*roles: str):
    def dependency(context: dict = Depends(get_current_context)) -> dict:
        if context["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return context
    return dependency
