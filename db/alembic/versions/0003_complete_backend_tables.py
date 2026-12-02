"""Esquema completo operativo de todos los microservicios backend de KronLearn.

Revision ID: 0003_complete_backend_tables
Revises: 0002_universal_ai_config
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_complete_backend_tables"
down_revision: Union[str, Sequence[str], None] = "0002_universal_ai_config"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("learner_profiles") as batch_op:
        batch_op.add_column(sa.Column("full_name", sa.String(length=128), nullable=True))
        batch_op.add_column(sa.Column("country", sa.String(length=64), nullable=True))

    with op.batch_alter_table("course_levels") as batch_op:
        batch_op.alter_column("module_id", existing_type=sa.String(length=36), nullable=True)
        batch_op.add_column(sa.Column("course_id", sa.String(length=36), nullable=True))
        batch_op.add_column(
            sa.Column("passing_threshold", sa.Float(), nullable=False, server_default="70.0")
        )
        batch_op.create_index("ix_course_levels_course_id", ["course_id"], unique=False)

    with op.batch_alter_table("course_activities") as batch_op:
        batch_op.add_column(sa.Column("course_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("topic", sa.String(length=255), nullable=True))
        batch_op.add_column(
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())
        )
        batch_op.create_index("ix_course_activities_course_id", ["course_id"], unique=False)
        batch_op.create_index("ix_course_activities_topic", ["topic"], unique=False)

    with op.batch_alter_table("evaluations") as batch_op:
        batch_op.add_column(sa.Column("module_id", sa.String(length=64), nullable=True))

    op.create_table(
        "diagnostic_scenarios",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "profile_id",
            sa.String(length=36),
            sa.ForeignKey("learner_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("option_a", sa.Text(), nullable=False),
        sa.Column("option_b", sa.Text(), nullable=False),
        sa.Column("option_c", sa.Text(), nullable=False),
        sa.Column("selected_option", sa.String(length=4), nullable=True),
    )
    op.create_index("ix_diagnostic_scenarios_profile_id", "diagnostic_scenarios", ["profile_id"])

    op.create_table(
        "course_blueprints",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("profile_id", sa.String(length=64), nullable=False),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("blueprint_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_course_blueprints_user_ref", "course_blueprints", ["user_ref"])
    op.create_index("ix_course_blueprints_topic", "course_blueprints", ["topic"])

    op.create_table(
        "curriculum_reviews",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("level_id", sa.String(length=64), nullable=False),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("reviewer_note", sa.Text(), nullable=True),
        sa.Column("ai_feedback", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_curriculum_reviews_level_id", "curriculum_reviews", ["level_id"])

    op.create_table(
        "quick_training",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("option_a", sa.String(length=500), nullable=False),
        sa.Column("option_b", sa.String(length=500), nullable=False),
        sa.Column("option_c", sa.String(length=500), nullable=False),
        sa.Column("option_d", sa.String(length=500), nullable=False),
        sa.Column("correct_option", sa.String(length=1), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quick_training_topic", "quick_training", ["topic"])
    op.create_index("ix_quick_training_active", "quick_training", ["active"])

    op.create_table(
        "level_questions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "level_id",
            sa.String(length=36),
            sa.ForeignKey("course_levels.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_option", sa.String(length=4), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
    )
    op.create_index("ix_level_questions_level_id", "level_questions", ["level_id"])

    op.create_table(
        "user_level_progress",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column(
            "course_id",
            sa.String(length=36),
            sa.ForeignKey("courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "level_id",
            sa.String(length=36),
            sa.ForeignKey("course_levels.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_ref", "level_id", name="uq_user_level_progress"),
    )
    op.create_index("ix_user_level_progress_user_ref", "user_level_progress", ["user_ref"])

    op.create_table(
        "user_course_completions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column(
            "course_id",
            sa.String(length=36),
            sa.ForeignKey("courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("certificate_code", sa.String(length=64), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_ref", "course_id", name="uq_user_course_completion"),
    )
    op.create_index("ix_user_course_completions_user_ref", "user_course_completions", ["user_ref"])

    op.create_table(
        "debate_prompts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_debate_prompts_topic", "debate_prompts", ["topic"])

    op.create_table(
        "debate_answers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "prompt_id",
            sa.String(length=36),
            sa.ForeignKey("debate_prompts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("author_name", sa.String(length=128), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_debate_answers_prompt_id", "debate_answers", ["prompt_id"])
    op.create_index("ix_debate_answers_user_ref", "debate_answers", ["user_ref"])

    op.create_table(
        "coaching_user_context",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False, unique=True),
        sa.Column("display_name", sa.String(length=128), nullable=False),
        sa.Column("current_topic", sa.String(length=255), nullable=False),
        sa.Column("emotional_state", sa.String(length=32), nullable=False),
        sa.Column("key_points", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coaching_user_context_user_ref", "coaching_user_context", ["user_ref"])

    op.create_table(
        "coaching_conversation_turns",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "context_id",
            sa.String(length=36),
            sa.ForeignKey("coaching_user_context.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("emotion", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coaching_conversation_turns_context_id", "coaching_conversation_turns", ["context_id"])

    op.create_table(
        "coaching_interactions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("module_id", sa.String(length=64), nullable=True),
        sa.Column("context_type", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coaching_interactions_user_ref", "coaching_interactions", ["user_ref"])
    op.create_index("ix_coaching_interactions_module_id", "coaching_interactions", ["module_id"])

    op.create_table(
        "challenges",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("challenger_ref", sa.String(length=128), nullable=False),
        sa.Column("challenged_ref", sa.String(length=128), nullable=False),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("course_id", sa.String(length=64), nullable=True),
        sa.Column("level_id", sa.String(length=64), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_challenges_challenger_ref", "challenges", ["challenger_ref"])
    op.create_index("ix_challenges_challenged_ref", "challenges", ["challenged_ref"])

    op.create_table(
        "user_points",
        sa.Column("user_ref", sa.String(length=128), primary_key=True),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("last_updated", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("user_ref", sa.String(length=255), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notifications_user_ref", "notifications", ["user_ref"])

    op.create_table(
        "certificates",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("course_name", sa.String(length=255), nullable=False),
        sa.Column("certificate_code", sa.String(length=64), nullable=False, unique=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pdf_url", sa.String(length=512), nullable=True),
    )
    op.create_index("ix_certificates_user_ref", "certificates", ["user_ref"])
    op.create_index("ix_certificates_student_name", "certificates", ["student_name"])
    op.create_index("ix_certificates_course_name", "certificates", ["course_name"])
    op.create_index("ix_certificates_certificate_code", "certificates", ["certificate_code"], unique=True)


def downgrade() -> None:
    op.drop_table("certificates")
    op.drop_table("notifications")
    op.drop_table("user_points")
    op.drop_table("challenges")
    op.drop_table("coaching_interactions")
    op.drop_table("coaching_conversation_turns")
    op.drop_table("coaching_user_context")
    op.drop_table("debate_answers")
    op.drop_table("debate_prompts")
    op.drop_table("user_course_completions")
    op.drop_table("user_level_progress")
    op.drop_table("level_questions")
    op.drop_table("quick_training")
    op.drop_table("curriculum_reviews")
    op.drop_table("course_blueprints")
    op.drop_table("diagnostic_scenarios")

    with op.batch_alter_table("evaluations") as batch_op:
        batch_op.drop_column("module_id")

    with op.batch_alter_table("course_activities") as batch_op:
        batch_op.drop_index("ix_course_activities_topic")
        batch_op.drop_index("ix_course_activities_course_id")
        batch_op.drop_column("created_at")
        batch_op.drop_column("topic")
        batch_op.drop_column("course_id")

    with op.batch_alter_table("course_levels") as batch_op:
        batch_op.drop_index("ix_course_levels_course_id")
        batch_op.drop_column("passing_threshold")
        batch_op.drop_column("course_id")
        batch_op.alter_column("module_id", existing_type=sa.String(length=36), nullable=False)

    with op.batch_alter_table("learner_profiles") as batch_op:
        batch_op.drop_column("country")
        batch_op.drop_column("full_name")
