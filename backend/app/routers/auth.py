"""Registration, login and tenant selection endpoints."""
from __future__ import annotations
import re
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth import hash_password, verify_password, issue_access_token, get_current_context
from app.config import settings
from app.db import get_db
from app.models.identity import Membership, Tenant, User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, TenantResponse, MemberCreateRequest, MemberResponse

router = APIRouter(prefix="/auth", tags=["authentication"])

def _slug(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:60] or "workspace"
    return f"{base}-{secrets.token_hex(3)}"

def _token(user: User, tenant_id: str, role: str) -> TokenResponse:
    return TokenResponse(access_token=issue_access_token(user, tenant_id, role),
        expires_in=settings.access_token_expire_minutes * 60, tenant_id=tenant_id, role=role)

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.execute(select(User.id).where(User.email == email)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    try:
        user = User(email=email, full_name=payload.full_name.strip(),
                    password_hash=hash_password(payload.password))
        tenant = Tenant(name=payload.organization_name.strip(), slug=_slug(payload.organization_name))
        db.add_all([user, tenant])
        db.flush()
        membership = Membership(user_id=user.id, tenant_id=tenant.id, role="OWNER")
        db.add(membership)
        db.commit()
        return _token(user, tenant.id, "OWNER")
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account registration conflict")

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == payload.email.lower())).scalar_one_or_none()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    membership = db.execute(select(Membership).where(Membership.user_id == user.id)
                            .order_by(Membership.created_at)).scalars().first()
    if not membership:
        raise HTTPException(status_code=403, detail="No active workspace membership")
    return _token(user, membership.tenant_id, membership.role)

@router.get("/me")
def me(context: dict = Depends(get_current_context)):
    user = context["user"]
    return {"id": user.id, "email": user.email, "full_name": user.full_name,
            "tenant_id": context["tenant_id"], "role": context["role"]}

@router.get("/tenants", response_model=list[TenantResponse])
def list_tenants(context: dict = Depends(get_current_context), db: Session = Depends(get_db)):
    rows = db.execute(select(Membership, Tenant).join(Tenant).where(
        Membership.user_id == context["user"].id)).all()
    return [TenantResponse(id=t.id, name=t.name, slug=t.slug, role=m.role) for m, t in rows]

@router.post("/tenants/{tenant_id}/switch", response_model=TokenResponse)
def switch_tenant(tenant_id: str, context: dict = Depends(get_current_context),
                  db: Session = Depends(get_db)):
    membership = db.execute(select(Membership).where(
        Membership.user_id == context["user"].id, Membership.tenant_id == tenant_id)).scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return _token(context["user"], tenant_id, membership.role)


@router.get("/tenants/{tenant_id}/members", response_model=list[MemberResponse])
def list_members(tenant_id: str, context: dict = Depends(get_current_context), db: Session = Depends(get_db)):
    if tenant_id != context["tenant_id"] or context["role"] not in {"OWNER", "ADMIN"}:
        raise HTTPException(status_code=403, detail="Workspace administrator access required")
    rows = db.execute(select(Membership, User).join(User).where(Membership.tenant_id == tenant_id)).all()
    return [MemberResponse(user_id=u.id, email=u.email, full_name=u.full_name, role=m.role) for m, u in rows]

@router.post("/tenants/{tenant_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def add_member(tenant_id: str, payload: MemberCreateRequest, context: dict = Depends(get_current_context), db: Session = Depends(get_db)):
    if tenant_id != context["tenant_id"] or context["role"] not in {"OWNER", "ADMIN"}:
        raise HTTPException(status_code=403, detail="Workspace administrator access required")
    if payload.role == "ADMIN" and context["role"] != "OWNER":
        raise HTTPException(status_code=403, detail="Only workspace owners can grant administrator access")
    user = db.execute(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User must create an AEGIS account before being added")
    existing = db.execute(select(Membership).where(Membership.user_id == user.id, Membership.tenant_id == tenant_id)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="User is already a workspace member")
    membership = Membership(user_id=user.id, tenant_id=tenant_id, role=payload.role)
    db.add(membership); db.commit()
    return MemberResponse(user_id=user.id, email=user.email, full_name=user.full_name, role=membership.role)

@router.delete("/tenants/{tenant_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(tenant_id: str, user_id: str, context: dict = Depends(get_current_context), db: Session = Depends(get_db)):
    if tenant_id != context["tenant_id"] or context["role"] not in {"OWNER", "ADMIN"}:
        raise HTTPException(status_code=403, detail="Workspace administrator access required")
    if user_id == context["user"].id:
        raise HTTPException(status_code=400, detail="Use account controls to leave a workspace")
    target = db.execute(select(Membership).where(Membership.user_id == user_id, Membership.tenant_id == tenant_id)).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if target.role == "OWNER":
        raise HTTPException(status_code=403, detail="Workspace owner cannot be removed")
    if context["role"] == "ADMIN" and target.role == "ADMIN":
        raise HTTPException(status_code=403, detail="Administrators cannot remove other administrators")
    db.delete(target); db.commit()
