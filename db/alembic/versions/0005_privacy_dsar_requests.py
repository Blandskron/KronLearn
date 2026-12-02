"""Tabla dsar_requests para derechos ARCO/ARCOP.

Revision ID: 0005_privacy_dsar_requests
Revises: 0004_privacy_consent_records
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_privacy_dsar_requests"
down_revision: Union[str, Sequence[str], None] = "0004_privacy_consent_records"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "dsar_requests",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("request_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_dsar_requests_user_ref", "dsar_requests", ["user_ref"])
    op.create_index("idx_dsar_user_type", "dsar_requests", ["user_ref", "request_type", "status"])


def downgrade() -> None:
    op.drop_index("idx_dsar_user_type", table_name="dsar_requests")
    op.drop_index("ix_dsar_requests_user_ref", table_name="dsar_requests")
    op.drop_table("dsar_requests")
