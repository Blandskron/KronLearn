"""Tablas evaluation_appeals y peer_reviews, y desacoplamiento de FKs en evaluations.

Revision ID: 0011_eval_appeals_peer_reviews
Revises: 0010_curriculum_reviews_user_ref
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "0011_eval_appeals_peer_reviews"
down_revision: Union[str, Sequence[str], None] = "0010_curriculum_reviews_user_ref"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Nombres que PostgreSQL asignó a las FK de evaluations (0001/0003 no les dio nombre explícito).
_LEGACY_EVALUATION_FKS = ("evaluations_course_id_fkey", "evaluations_level_id_fkey", "evaluations_rubric_id_fkey")


def _widen_evaluation_columns() -> None:
    op.alter_column("evaluations", "course_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=False)
    op.alter_column("evaluations", "level_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=False)
    op.alter_column("evaluations", "rubric_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=True)


def _upgrade_evaluations_offline() -> None:
    """SQL sin conexión (``db_manager.py export-sql``): no hay BD que inspeccionar, así que se usan los
    nombres conocidos con ``IF EXISTS`` / ``IF NOT EXISTS``. Solo PostgreSQL, el destino de la exportación."""
    for name in _LEGACY_EVALUATION_FKS:
        op.execute(f"ALTER TABLE evaluations DROP CONSTRAINT IF EXISTS {name}")
    _widen_evaluation_columns()
    op.execute("CREATE INDEX IF NOT EXISTS ix_evaluations_course_id ON evaluations (course_id)")


def upgrade() -> None:
    if context.is_offline_mode():
        _upgrade_evaluations_offline()
    else:
        _upgrade_evaluations_online()
    _create_appeal_and_review_tables()


def _upgrade_evaluations_online() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    dialect = bind.dialect.name

    # Desacoplar FKs rígidas cross-service en evaluations y ampliar course_id/level_id a String(64)
    if dialect == "sqlite":
        with op.batch_alter_table("evaluations", recreate="always") as batch_op:
            batch_op.alter_column("course_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=False)
            batch_op.alter_column("level_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=False)
            batch_op.alter_column("rubric_id", existing_type=sa.String(length=36), type_=sa.String(length=64), nullable=True)
    else:
        for fk in inspector.get_foreign_keys("evaluations"):
            cols = set(fk.get("constrained_columns") or [])
            if cols & {"course_id", "level_id", "rubric_id"} and fk.get("name"):
                op.drop_constraint(fk["name"], "evaluations", type_="foreignkey")
        _widen_evaluation_columns()

    existing_eval_indexes = {idx["name"] for idx in inspector.get_indexes("evaluations")}
    if "ix_evaluations_course_id" not in existing_eval_indexes:
        op.create_index("ix_evaluations_course_id", "evaluations", ["course_id"])


def _create_appeal_and_review_tables() -> None:
    op.create_table(
        "evaluation_appeals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("evaluation_id", sa.String(length=64), nullable=False),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued_for_human_review"),
        sa.Column("reviewer_ref", sa.String(length=128), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_evaluation_appeals_evaluation_id", "evaluation_appeals", ["evaluation_id"])
    op.create_index("ix_evaluation_appeals_user_ref", "evaluation_appeals", ["user_ref"])

    op.create_table(
        "peer_reviews",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("evaluation_id", sa.String(length=64), nullable=False),
        sa.Column("reviewer_ref", sa.String(length=128), nullable=False),
        sa.Column("clarity_score", sa.Float(), nullable=False),
        sa.Column("depth_score", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_peer_reviews_evaluation_id", "peer_reviews", ["evaluation_id"])
    op.create_index("ix_peer_reviews_reviewer_ref", "peer_reviews", ["reviewer_ref"])


def downgrade() -> None:
    op.drop_index("ix_peer_reviews_reviewer_ref", table_name="peer_reviews")
    op.drop_index("ix_peer_reviews_evaluation_id", table_name="peer_reviews")
    op.drop_table("peer_reviews")

    op.drop_index("ix_evaluation_appeals_user_ref", table_name="evaluation_appeals")
    op.drop_index("ix_evaluation_appeals_evaluation_id", table_name="evaluation_appeals")
    op.drop_table("evaluation_appeals")

    op.drop_index("ix_evaluations_course_id", table_name="evaluations")
