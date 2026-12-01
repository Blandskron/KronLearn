"""Esquema inicial unificado multi-temática KronLearn.

Revision ID: 0001_initial_unified
Revises:
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_unified"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learner_profiles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("target_topic", sa.String(length=255), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("age_band", sa.String(length=32), nullable=False),
        sa.Column("prior_knowledge_level", sa.String(length=32), nullable=False),
        sa.Column("pace", sa.String(length=32), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("profile_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learner_profiles_user_ref", "learner_profiles", ["user_ref"])

    op.create_table(
        "rubrics",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("passing_threshold", sa.Float(), nullable=False),
        sa.Column("evaluation_methodology", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "rubric_criteria",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("rubric_id", sa.String(length=36), sa.ForeignKey("rubrics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("levels_spec", sa.JSON(), nullable=False),
    )
    op.create_index("ix_rubric_criteria_rubric_id", "rubric_criteria", ["rubric_id"])

    op.create_table(
        "courses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("learner_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("learning_outcomes", sa.JSON(), nullable=False),
        sa.Column("is_catalog_seed", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_courses_user_ref", "courses", ["user_ref"])
    op.create_index("ix_courses_topic", "courses", ["topic"])

    op.create_table(
        "course_modules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
    )
    op.create_index("idx_course_modules_order", "course_modules", ["course_id", "order_index"])

    op.create_table(
        "course_levels",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("module_id", sa.String(length=36), sa.ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rubric_id", sa.String(length=36), sa.ForeignKey("rubrics.id", ondelete="SET NULL"), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("learning_objectives", sa.JSON(), nullable=False),
    )
    op.create_index("idx_course_levels_order", "course_levels", ["module_id", "order_index"])

    op.create_table(
        "course_activities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("level_id", sa.String(length=36), sa.ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=True),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("extra_metadata", sa.JSON(), nullable=False),
    )
    op.create_index("ix_course_activities_level_id", "course_activities", ["level_id"])

    op.create_table(
        "glossary_terms",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=True),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("term", sa.String(length=255), nullable=False),
        sa.Column("definition", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_glossary_topic_term", "glossary_terms", ["topic", "term"])

    op.create_table(
        "user_course_progress",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("level_id", sa.String(length=36), sa.ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("mastery_score", sa.Float(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_ref", "level_id", name="uq_user_level_progress"),
    )
    op.create_index("ix_user_course_progress_user_ref", "user_course_progress", ["user_ref"])

    op.create_table(
        "user_activity_progress",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("activity_id", sa.String(length=36), sa.ForeignKey("course_activities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("progress_ratio", sa.Float(), nullable=False),
        sa.Column("artifacts", sa.JSON(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_ref", "activity_id", name="uq_user_activity_progress"),
    )
    op.create_index("ix_user_activity_progress_user_ref", "user_activity_progress", ["user_ref"])

    op.create_table(
        "evaluations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("level_id", sa.String(length=36), sa.ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rubric_id", sa.String(length=36), sa.ForeignKey("rubrics.id", ondelete="SET NULL"), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("objective_met", sa.Boolean(), nullable=False),
        sa.Column("signal_payload", sa.JSON(), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_evaluations_user_ref", "evaluations", ["user_ref"])

    op.create_table(
        "ai_traces",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("trace_id", sa.String(length=64), nullable=False),
        sa.Column("agent_name", sa.String(length=64), nullable=False),
        sa.Column("user_ref", sa.String(length=128), nullable=True),
        sa.Column("model_name", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("schema_valid", sa.Boolean(), nullable=False),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_traces_trace_id", "ai_traces", ["trace_id"])
    op.create_index("ix_ai_traces_agent_name", "ai_traces", ["agent_name"])

    op.create_table(
        "outbox_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("aggregate_id", sa.String(length=128), nullable=False),
        sa.Column("trace_id", sa.String(length=64), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_outbox_pending", "outbox_events", ["status", "created_at"])


def downgrade() -> None:
    op.drop_table("outbox_events")
    op.drop_table("ai_traces")
    op.drop_table("evaluations")
    op.drop_table("user_activity_progress")
    op.drop_table("user_course_progress")
    op.drop_table("glossary_terms")
    op.drop_table("course_activities")
    op.drop_table("course_levels")
    op.drop_table("rubric_criteria")
    op.drop_table("rubrics")
    op.drop_table("course_modules")
    op.drop_table("courses")
    op.drop_table("learner_profiles")
