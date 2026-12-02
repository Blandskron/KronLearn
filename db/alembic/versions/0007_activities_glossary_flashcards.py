"""Restricciones de unicidad en glosario, índice compuesto en actividades y tabla SM-2 user_flashcard_progress.

Revision ID: 0007_activities_flashcards
Revises: 0006_privacy_audit_logs
Create Date: 2026-12-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_activities_flashcards"
down_revision: Union[str, Sequence[str], None] = "0006_privacy_audit_logs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_course_activities_course_level",
        "course_activities",
        ["course_id", "level_id"],
        unique=False,
    )

    with op.batch_alter_table("glossary_terms") as batch_op:
        batch_op.create_unique_constraint("uq_glossary_topic_term", ["topic", "term"])

    op.create_table(
        "user_flashcard_progress",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column(
            "term_id",
            sa.String(length=36),
            sa.ForeignKey("glossary_terms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("repetitions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interval_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ease_factor", sa.Float(), nullable=False, server_default="2.5"),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_ref", "term_id", name="uq_user_flashcard_progress"),
    )
    op.create_index("ix_user_flashcard_progress_user_ref", "user_flashcard_progress", ["user_ref"])
    op.create_index("ix_user_flashcard_progress_next_review", "user_flashcard_progress", ["user_ref", "next_review_at"])


def downgrade() -> None:
    op.drop_index("ix_user_flashcard_progress_next_review", table_name="user_flashcard_progress")
    op.drop_index("ix_user_flashcard_progress_user_ref", table_name="user_flashcard_progress")
    op.drop_table("user_flashcard_progress")

    with op.batch_alter_table("glossary_terms") as batch_op:
        batch_op.drop_constraint("uq_glossary_topic_term", type_="unique")

    op.drop_index("ix_course_activities_course_level", table_name="course_activities")
