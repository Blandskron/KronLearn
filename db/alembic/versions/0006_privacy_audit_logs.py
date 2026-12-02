"""Tabla privacy_audit_logs para trazabilidad sin PII en claro.

Revision ID: 0006_privacy_audit_logs
Revises: 0005_privacy_dsar_requests
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_privacy_audit_logs"
down_revision: Union[str, Sequence[str], None] = "0005_privacy_dsar_requests"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "privacy_audit_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("actor_ref_hash", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("trace_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_privacy_audit_logs_actor_ref_hash", "privacy_audit_logs", ["actor_ref_hash"])
    op.create_index("idx_privacy_audit_action", "privacy_audit_logs", ["action", "created_at"])


def downgrade() -> None:
    op.drop_index("idx_privacy_audit_action", table_name="privacy_audit_logs")
    op.drop_index("ix_privacy_audit_logs_actor_ref_hash", table_name="privacy_audit_logs")
    op.drop_table("privacy_audit_logs")
