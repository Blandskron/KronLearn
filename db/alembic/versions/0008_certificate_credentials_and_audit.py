"""Tablas certificate_credentials y certificate_audit_events para kronlearn-certificates-service.

Revision ID: 0008_cert_credentials_audit
Revises: 0007_activities_flashcards
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008_cert_credentials_audit"
down_revision: Union[str, Sequence[str], None] = "0007_activities_flashcards"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "certificate_credentials",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "certificate_id",
            sa.Integer(),
            sa.ForeignKey("certificates.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("certificate_code", sa.String(length=64), nullable=False, unique=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True, unique=True),
        sa.Column("certificate_type", sa.String(length=32), nullable=False, server_default="completion"),
        sa.Column("discipline", sa.String(length=128), nullable=True),
        sa.Column("difficulty_level", sa.String(length=64), nullable=True),
        sa.Column("language", sa.String(length=8), nullable=False, server_default="es"),
        sa.Column("course_id", sa.String(length=64), nullable=True),
        sa.Column("course_version", sa.String(length=32), nullable=True),
        sa.Column("rubric_id", sa.String(length=64), nullable=True),
        sa.Column("rubric_version", sa.String(length=32), nullable=True),
        sa.Column("evaluation_score", sa.Float(), nullable=True),
        sa.Column("duration_hours", sa.Float(), nullable=True),
        sa.Column("competencies_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column(
            "issuer_name",
            sa.String(length=128),
            nullable=False,
            server_default="KronLearn · BLANDSKRON",
        ),
        sa.Column("template_version", sa.String(length=32), nullable=False, server_default="2.0.0"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="valid"),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason", sa.String(length=512), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("integrity_sha256", sa.String(length=64), nullable=True),
        sa.Column("pdf_sha256", sa.String(length=64), nullable=True),
        sa.Column("signature_hmac", sa.String(length=128), nullable=True),
        sa.Column("credential_snapshot_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_certificate_credentials_code", "certificate_credentials", ["certificate_code"], unique=True)
    op.create_index(
        "ix_certificate_credentials_idempotency_key",
        "certificate_credentials",
        ["idempotency_key"],
        unique=True,
    )
    op.create_index("ix_certificate_credentials_course_id", "certificate_credentials", ["course_id"])
    op.create_index("ix_certificate_credentials_status", "certificate_credentials", ["status"])

    op.create_table(
        "certificate_audit_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("certificate_code", sa.String(length=64), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("actor_ref", sa.String(length=128), nullable=True),
        sa.Column("detail", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_certificate_audit_events_code", "certificate_audit_events", ["certificate_code"])
    op.create_index("ix_certificate_audit_events_type", "certificate_audit_events", ["event_type"])
    op.create_index(
        "idx_cert_audit_code_created",
        "certificate_audit_events",
        ["certificate_code", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_cert_audit_code_created", table_name="certificate_audit_events")
    op.drop_index("ix_certificate_audit_events_type", table_name="certificate_audit_events")
    op.drop_index("ix_certificate_audit_events_code", table_name="certificate_audit_events")
    op.drop_table("certificate_audit_events")

    op.drop_index("ix_certificate_credentials_status", table_name="certificate_credentials")
    op.drop_index("ix_certificate_credentials_course_id", table_name="certificate_credentials")
    op.drop_index("ix_certificate_credentials_idempotency_key", table_name="certificate_credentials")
    op.drop_index("ix_certificate_credentials_code", table_name="certificate_credentials")
    op.drop_table("certificate_credentials")
