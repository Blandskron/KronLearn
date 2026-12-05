"""Privacidad y abuso en gamificación: ocultarse del leaderboard y registro de otorgamientos rechazados.

- ``user_points.hidden_from_leaderboard``: preferencia del usuario para no aparecer en el ranking
  público ni en la liga semanal (por defecto visible, como hasta ahora).
- ``points_award_rejections``: cada otorgamiento interno rechazado por superar el tope diario del
  servicio emisor queda registrado para auditoría y detección de abuso (se purga por retención).

Revision ID: 0014_gamification_privacy_abuse
Revises: 0013_gamification_progress
Create Date: 2026-12-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0014_gamification_privacy_abuse"
down_revision: Union[str, Sequence[str], None] = "0013_gamification_progress"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("user_points") as batch:
        batch.add_column(
            sa.Column("hidden_from_leaderboard", sa.Boolean(), nullable=False, server_default=sa.false())
        )

    op.create_table(
        "points_award_rejections",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("issuer_service", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("reason", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_points_award_rejections_issuer_created", "points_award_rejections", ["issuer_service", "created_at"]
    )
    op.create_index("ix_points_award_rejections_user", "points_award_rejections", ["user_ref"])


def downgrade() -> None:
    op.drop_index("ix_points_award_rejections_user", table_name="points_award_rejections")
    op.drop_index("ix_points_award_rejections_issuer_created", table_name="points_award_rejections")
    op.drop_table("points_award_rejections")
    with op.batch_alter_table("user_points") as batch:
        batch.drop_column("hidden_from_leaderboard")
