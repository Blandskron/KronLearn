"""Ledger de puntos (points_transactions) e índice de ranking en user_points.

Cada otorgamiento o ajuste de puntos queda registrado como un movimiento inmutable con su
origen, servicio emisor y clave de idempotencia. El backfill crea un movimiento de apertura
(source='migration') por cada saldo existente, de modo que la suma del ledger por usuario
coincide con user_points.total_points desde el primer momento.

Revision ID: 0012_points_ledger
Revises: 0011_eval_appeals_peer_reviews
Create Date: 2026-12-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0012_points_ledger"
down_revision: Union[str, Sequence[str], None] = "0011_eval_appeals_peer_reviews"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OPENING_INSERT = """
INSERT INTO points_transactions (
    id, user_ref, delta_requested, delta_applied, balance_after, source, source_ref,
    reason, issuer_service, actor_ref, idempotency_key, created_at
)
SELECT {uuid_expr}, user_ref, total_points, total_points, total_points, 'migration', NULL,
       'Saldo de apertura al crear el ledger', 'migration', NULL, 'opening-balance', last_updated
FROM user_points
WHERE total_points <> 0
"""

_UUID_EXPR_BY_DIALECT = {
    # gen_random_uuid() es nativo desde PostgreSQL 13.
    "postgresql": "CAST(gen_random_uuid() AS VARCHAR(36))",
    "sqlite": "lower(hex(randomblob(16)))",
}


def upgrade() -> None:
    op.create_table(
        "points_transactions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("delta_requested", sa.Integer(), nullable=False),
        sa.Column("delta_applied", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("source_ref", sa.String(length=128), nullable=True),
        sa.Column("reason", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("issuer_service", sa.String(length=64), nullable=False),
        sa.Column("actor_ref", sa.String(length=128), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "issuer_service",
            "user_ref",
            "idempotency_key",
            name="uq_points_transactions_issuer_user_key",
        ),
        sa.CheckConstraint("balance_after >= 0", name="ck_points_transactions_balance_non_negative"),
    )
    op.create_index(
        "ix_points_transactions_user_created", "points_transactions", ["user_ref", "created_at"]
    )
    op.create_index(
        "ix_user_points_ranking", "user_points", [sa.text("total_points DESC"), "user_ref"]
    )

    dialect = op.get_context().dialect.name
    uuid_expr = _UUID_EXPR_BY_DIALECT.get(dialect)
    if uuid_expr is None:
        raise NotImplementedError(f"Backfill del ledger no soportado para el dialecto '{dialect}'")
    op.execute(_OPENING_INSERT.format(uuid_expr=uuid_expr))


def downgrade() -> None:
    # Elimina el historial de movimientos; los saldos en user_points se conservan intactos.
    op.drop_index("ix_user_points_ranking", table_name="user_points")
    op.drop_index("ix_points_transactions_user_created", table_name="points_transactions")
    op.drop_table("points_transactions")
