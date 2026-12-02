"""Tabla consent_records conforme a ISO/IEC TS 27560:2023.

Revision ID: 0004_privacy_consent_records
Revises: 0003_complete_backend_tables
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_privacy_consent_records"
down_revision: Union[str, Sequence[str], None] = "0003_complete_backend_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "consent_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("purpose", sa.String(length=64), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False),
        sa.Column("legal_basis", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("evidence_hash", sa.String(length=128), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_consent_records_user_ref", "consent_records", ["user_ref"])
    op.create_index("idx_consent_user_purpose", "consent_records", ["user_ref", "purpose", "status"])


def downgrade() -> None:
    op.drop_index("idx_consent_user_purpose", table_name="consent_records")
    op.drop_index("ix_consent_records_user_ref", table_name="consent_records")
    op.drop_table("consent_records")
