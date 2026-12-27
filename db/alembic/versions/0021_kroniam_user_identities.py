"""Tabla ``user_identities`` para mapear identidades KronIAM ``(issuer, subject)`` -> ``user_ref``.

Conforme al contrato de KronIAM:
- Cada persona se identifica únicamente por ``(iss, sub)`` y nunca por correo electrónico.
- Conserva opcionalmente ``legacy_user_ref`` (el antiguo ``auth_user.id`` de ``kronlearn-auth-service``)
  para trazabilidad e idempotencia al migrar datos existentes a KronIAM.

No destructiva: solo crea una tabla nueva y sus índices. El downgrade la elimina.

Revision ID: 0021_kroniam_user_identities
Revises: 0020_notifications_reliability
Create Date: 2026-12-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0021_kroniam_user_identities"
down_revision: Union[str, Sequence[str], None] = "0020_notifications_reliability"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_identities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("issuer", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=128), nullable=False),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("legacy_user_ref", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("issuer", "subject", name="uq_user_identities_issuer_subject"),
        sa.UniqueConstraint("user_ref", name="uq_user_identities_user_ref"),
        sa.UniqueConstraint("legacy_user_ref", name="uq_user_identities_legacy_user_ref"),
    )
    op.create_index("ix_user_identities_org", "user_identities", ["organization_id"])


def downgrade() -> None:
    op.drop_index("ix_user_identities_org", table_name="user_identities")
    op.drop_table("user_identities")
