"""Configuración dinámica de proveedores IA y versionado de cursos.

Revision ID: 0002_universal_ai_config
Revises: 0001_initial_unified
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_universal_ai_config"
down_revision: Union[str, Sequence[str], None] = "0001_initial_unified"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_provider_configs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("capability", sa.String(length=64), nullable=False),
        sa.Column("provider_type", sa.String(length=32), nullable=False),
        sa.Column("base_url", sa.String(length=255), nullable=True),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("api_key_env_var", sa.String(length=64), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("rate_limit_rpm", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_ai_provider_cap_prio", "ai_provider_configs", ["capability", "is_active", "priority"])

    with op.batch_alter_table("courses") as batch_op:
        batch_op.add_column(sa.Column("parent_course_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("generation_metadata", sa.JSON(), nullable=False, server_default="{}"))
        batch_op.create_foreign_key(
            "fk_courses_parent_course_id", "courses", ["parent_course_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    with op.batch_alter_table("courses") as batch_op:
        batch_op.drop_constraint("fk_courses_parent_course_id", type_="foreignkey")
        batch_op.drop_column("generation_metadata")
        batch_op.drop_column("parent_course_id")

    op.drop_index("idx_ai_provider_cap_prio", table_name="ai_provider_configs")
    op.drop_table("ai_provider_configs")
