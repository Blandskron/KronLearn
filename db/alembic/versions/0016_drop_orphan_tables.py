"""Retira tablas sin servicio dueño: ``user_course_progress`` y ``ai_traces``.

- ``user_course_progress`` duplicaba ``user_level_progress`` (learning-paths), que es la fuente del progreso por
  nivel; ningún servicio la escribía ni la leía.
- ``ai_traces`` nunca se escribió: el gateway LLM guarda sus trazas en memoria y la observabilidad va por métricas
  y logs. Mantenerla solo agregaba datos personales potenciales (``user_ref``) sin dueño para la supresión.

El downgrade recrea ambas tablas vacías con la definición de ``0001``; las filas no se recuperan.
Requiere aprobación humana antes de aplicarse en producción (DROP TABLE).

Revision ID: 0016_drop_orphan_tables
Revises: 0015_profile_status_outbox
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0016_drop_orphan_tables"
down_revision: Union[str, Sequence[str], None] = "0015_profile_status_outbox"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_ai_traces_agent_name", table_name="ai_traces")
    op.drop_index("ix_ai_traces_trace_id", table_name="ai_traces")
    op.drop_table("ai_traces")
    op.drop_index("ix_user_course_progress_user_ref", table_name="user_course_progress")
    op.drop_table("user_course_progress")


def downgrade() -> None:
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
