"""Rachas persistentes, días de estudio e insignias de gamificación.

- ``user_streaks``: estado de racha por usuario (actual, máxima, último día de estudio en su zona
  horaria, protectores disponibles). Se actualiza solo con eventos de estudio emitidos por servicios.
- ``user_study_days``: un registro por usuario y día local con actividad de estudio; es la evidencia
  de la racha y el historial que ve el estudiante.
- ``user_badges``: insignias obtenidas, una por código y usuario, con la transacción que las originó.

El backfill otorga las insignias de rango que ya corresponden a cada saldo existente, con los
umbrales vigentes al crear esta revisión (5000 puntos por rango). Las rachas no se migran: hasta
ahora vivían en memoria del proceso y no hay datos que conservar.

Revision ID: 0013_gamification_progress
Revises: 0012_points_ledger
Create Date: 2026-12-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0013_gamification_progress"
down_revision: Union[str, Sequence[str], None] = "0012_points_ledger"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Instantánea del catálogo de rangos al crear la revisión (no importar código de servicios en migraciones).
_TIER_BADGES_AT_REVISION = (
    (2, "BADGE-TIER-2-PRACTICANTE"),
    (3, "BADGE-TIER-3-ESPECIALISTA"),
    (4, "BADGE-TIER-4-ESTRATEGA"),
    (5, "BADGE-TIER-5-MAESTRO"),
)
_POINTS_PER_TIER_AT_REVISION = 5000

_UUID_EXPR_BY_DIALECT = {
    "postgresql": "CAST(gen_random_uuid() AS VARCHAR(36))",
    "sqlite": "lower(hex(randomblob(16)))",
}

_BADGE_BACKFILL = """
INSERT INTO user_badges (id, user_ref, badge_code, awarded_at, source_transaction_id)
SELECT {uuid_expr}, user_ref, :badge_code, last_updated, NULL
FROM user_points
WHERE total_points >= :min_points
"""


def upgrade() -> None:
    op.create_table(
        "user_streaks",
        sa.Column("user_ref", sa.String(length=128), primary_key=True),
        sa.Column("current_streak", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("longest_streak", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_study_date", sa.Date(), nullable=True),
        sa.Column("freezes_available", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="UTC"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("current_streak >= 0", name="ck_user_streaks_current_non_negative"),
        sa.CheckConstraint("longest_streak >= current_streak", name="ck_user_streaks_longest_gte_current"),
        sa.CheckConstraint("freezes_available >= 0", name="ck_user_streaks_freezes_non_negative"),
    )
    op.create_table(
        "user_study_days",
        sa.Column("user_ref", sa.String(length=128), primary_key=True),
        sa.Column("study_date", sa.Date(), primary_key=True),
        sa.Column("first_source", sa.String(length=32), nullable=False),
        sa.Column("first_source_ref", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "user_badges",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("badge_code", sa.String(length=64), nullable=False),
        sa.Column("awarded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "source_transaction_id",
            sa.String(length=36),
            sa.ForeignKey("points_transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.UniqueConstraint("user_ref", "badge_code", name="uq_user_badges_user_code"),
    )

    dialect = op.get_context().dialect.name
    uuid_expr = _UUID_EXPR_BY_DIALECT.get(dialect)
    if uuid_expr is None:
        raise NotImplementedError(f"Backfill de insignias no soportado para el dialecto '{dialect}'")
    backfill = sa.text(_BADGE_BACKFILL.format(uuid_expr=uuid_expr))
    for level, badge_code in _TIER_BADGES_AT_REVISION:
        op.get_bind().execute(
            backfill,
            {"badge_code": badge_code, "min_points": (level - 1) * _POINTS_PER_TIER_AT_REVISION},
        )


def downgrade() -> None:
    # Elimina rachas, días de estudio e insignias; puntos y ledger no se tocan.
    op.drop_table("user_badges")
    op.drop_table("user_study_days")
    op.drop_table("user_streaks")
