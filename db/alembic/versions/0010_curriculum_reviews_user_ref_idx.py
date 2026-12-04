"""Índice en curriculum_reviews.user_ref para consultas y cumplimiento DSAR.

Revision ID: 0010_curriculum_reviews_user_ref
Revises: 0009_challenge_duel_scores
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0010_curriculum_reviews_user_ref"
down_revision: Union[str, Sequence[str], None] = "0009_challenge_duel_scores"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_curriculum_reviews_user_ref", "curriculum_reviews", ["user_ref"])


def downgrade() -> None:
    op.drop_index("ix_curriculum_reviews_user_ref", table_name="curriculum_reviews")
