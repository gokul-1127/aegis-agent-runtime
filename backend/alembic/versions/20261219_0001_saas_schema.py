"""Create SaaS schema and backfill legacy records into a private workspace."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "20261219_0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    from app.db import Base
    from app.models import identity, orchestration, task  # noqa: F401
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    tables = set(inspect(bind).get_table_names())
    tenant_id = "00000000-0000-4000-8000-000000000001"
    if bind.dialect.name == "postgresql":
        bind.execute(sa.text("INSERT INTO tenants (id, name, slug, status, created_at) VALUES (:id, :name, :slug, 'ACTIVE', CURRENT_TIMESTAMP) ON CONFLICT (id) DO NOTHING"), {"id":tenant_id,"name":"Legacy workspace","slug":"legacy-workspace"})
    else:
        exists = bind.execute(sa.text("SELECT id FROM tenants WHERE id=:id"), {"id":tenant_id}).first()
        if not exists:
            bind.execute(sa.text("INSERT INTO tenants (id, name, slug, status, created_at) VALUES (:id, 'Legacy workspace', 'legacy-workspace', 'ACTIVE', CURRENT_TIMESTAMP)"), {"id":tenant_id})
    for table in ("tasks", "workflows", "workflow_steps", "audit_events"):
        if table not in tables: continue
        columns = {c["name"] for c in inspect(bind).get_columns(table)}
        if "tenant_id" not in columns:
            op.add_column(table, sa.Column("tenant_id", sa.String(length=36), nullable=True))
        bind.execute(sa.text(f"UPDATE {table} SET tenant_id=:tenant_id WHERE tenant_id IS NULL"), {"tenant_id":tenant_id})
        if bind.dialect.name == "postgresql":
            op.alter_column(table, "tenant_id", existing_type=sa.String(length=36), nullable=False)
            existing_fks = inspect(bind).get_foreign_keys(table)
            has_tenant_fk = any(fk.get("referred_table") == "tenants" and fk.get("constrained_columns") == ["tenant_id"] for fk in existing_fks)
            if not has_tenant_fk:
                op.create_foreign_key(f"fk_{table}_tenant_id_tenants", table, "tenants", ["tenant_id"], ["id"], ondelete="CASCADE")
        existing_indexes = {idx["name"] for idx in inspect(bind).get_indexes(table)}
        index_name = f"ix_{table}_tenant_id"
        if index_name not in existing_indexes:
            op.create_index(index_name, table, ["tenant_id"], unique=False)

def downgrade():
    raise RuntimeError("Irreversible migration: legacy tenant backfill requires manual recovery")
