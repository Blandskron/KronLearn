"""Tabla challenge_duel_scores e índices en challenges para kronlearn-challenges-service.

Revision ID: 0009_challenge_duel_scores
Revises: 0008_cert_credentials_audit
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009_challenge_duel_scores"
down_revision: Union[str, Sequence[str], None] = "0008_cert_credentials_audit"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_challenges_created_at", "challenges", ["created_at"])
    op.create_index("ix_challenges_status", "challenges", ["status"])

    op.create_table(
        "challenge_duel_scores",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "challenge_id",
            sa.String(length=36),
            sa.ForeignKey("challenges.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("pseudonym_handle", sa.String(length=128), nullable=False),
        sa.Column("correct_answers", sa.Integer(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("challenge_id", "user_ref", name="uq_challenge_duel_scores_challenge_user"),
        sa.CheckConstraint("correct_answers >= 0 AND total_questions >= 1", name="ck_challenge_duel_scores_bounds"),
    )
    op.create_index("ix_challenge_duel_scores_challenge_id", "challenge_duel_scores", ["challenge_id"])
    op.create_index("ix_challenge_duel_scores_user_ref", "challenge_duel_scores", ["user_ref"])
    op.create_index("ix_challenge_duel_scores_pseudonym_handle", "challenge_duel_scores", ["pseudonym_handle"])
    op.create_index("ix_challenge_duel_scores_submitted_at", "challenge_duel_scores", ["submitted_at"])


def downgrade() -> None:
    op.drop_index("ix_challenge_duel_scores_submitted_at", table_name="challenge_duel_scores")
    op.drop_index("ix_challenge_duel_scores_pseudonym_handle", table_name="challenge_duel_scores")
    op.drop_index("ix_challenge_duel_scores_user_ref", table_name="challenge_duel_scores")
    op.drop_index("ix_challenge_duel_scores_challenge_id", table_name="challenge_duel_scores")
    op.drop_table("challenge_duel_scores")

    op.drop_index("ix_challenges_status", table_name="challenges")
    op.drop_index("ix_challenges_created_at", table_name="challenges")
