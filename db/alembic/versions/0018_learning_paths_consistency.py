"""Consistencia de datos de learning-paths (auditoría, Ciclo 2).

1. ``course_levels``: renumera los niveles con ``order_index`` repetido dentro de un curso (las lecturas
   concurrentes de ``GET /levels/me`` podían duplicar lecciones) y crea la unicidad ``(course_id, order_index)``.
2. ``user_level_progress.status``: un vocabulario cerrado (``in_progress``, ``passed``); ``completed`` pasa a
   ``passed`` y una restricción CHECK impide otros valores.
3. ``level_attempts``: historial de intentos por estudiante y nivel. Alimenta el enfriamiento entre intentos
   (compartido entre réplicas) y la exportación ARCO.
4. ``courses.sync_status``: estado de la sincronización de actividades con activities (``synced``,
   ``pending``, ``failed``) para reintentar las que fallaron.
5. Retira ``rubrics`` y ``rubric_criteria`` y la clave foránea ``course_levels.rubric_id``. La rúbrica forma
   parte del blueprint de curriculum y evaluation la recibe en cada petición; estas tablas solo se escribían
   desde learning-paths con SQL directo y ningún servicio las leía.

**Destructiva (requiere aprobación humana):** el paso 5 borra las filas de ``rubrics`` y ``rubric_criteria``.
El downgrade recrea ambas tablas vacías; el renumerado del paso 1 no se deshace.

Revision ID: 0018_learning_paths_consistency
Revises: 0017_level_question_integrity
Create Date: 2026-12-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import context, op

revision: str = "0018_learning_paths_consistency"
down_revision: Union[str, Sequence[str], None] = "0017_level_question_integrity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_levels = sa.table(
    "course_levels",
    sa.column("id", sa.String),
    sa.column("course_id", sa.String),
    sa.column("order_index", sa.Integer),
)


def _renumber_duplicated_orders() -> None:
    """Deja cada curso con órdenes 1..n sin huecos ni repetidos, respetando el orden previo (orden, id)."""
    bind = op.get_bind()
    duplicated = bind.execute(
        sa.select(_levels.c.course_id)
        .where(_levels.c.course_id.is_not(None))
        .group_by(_levels.c.course_id, _levels.c.order_index)
        .having(sa.func.count() > 1)
    ).scalars().all()
    for course_id in set(duplicated):
        rows = bind.execute(
            sa.select(_levels.c.id)
            .where(_levels.c.course_id == course_id)
            .order_by(_levels.c.order_index, _levels.c.id)
        ).scalars().all()
        for position, level_id in enumerate(rows, start=1):
            bind.execute(sa.update(_levels).where(_levels.c.id == level_id).values(order_index=position))


def _drop_rubric_fk() -> None:
    if context.is_offline_mode():
        op.execute("ALTER TABLE course_levels DROP CONSTRAINT IF EXISTS course_levels_rubric_id_fkey")
        return
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        # SQLite no aplica claves foráneas sin PRAGMA; recrear la tabla las quitaría junto con su nombre vacío.
        return
    for fk in sa.inspect(bind).get_foreign_keys("course_levels"):
        if "rubric_id" in (fk.get("constrained_columns") or []) and fk.get("name"):
            op.drop_constraint(fk["name"], "course_levels", type_="foreignkey")


def upgrade() -> None:
    if not context.is_offline_mode():
        _renumber_duplicated_orders()
    with op.batch_alter_table("course_levels") as batch:
        batch.create_unique_constraint("uq_course_levels_course_order", ["course_id", "order_index"])

    op.execute("UPDATE user_level_progress SET status = 'passed' WHERE status = 'completed' OR passed = TRUE")
    op.execute("UPDATE user_level_progress SET status = 'in_progress' WHERE status NOT IN ('passed', 'in_progress')")
    with op.batch_alter_table("user_level_progress") as batch:
        batch.create_check_constraint("ck_user_level_progress_status", "status IN ('in_progress', 'passed')")

    op.create_table(
        "level_attempts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "level_id", sa.String(length=36), sa.ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_level_attempts_user_level_created", "level_attempts", ["user_ref", "level_id", "created_at"])

    with op.batch_alter_table("courses") as batch:
        batch.add_column(sa.Column("sync_status", sa.String(length=16), nullable=False, server_default="synced"))

    _drop_rubric_fk()
    op.drop_index("ix_rubric_criteria_rubric_id", table_name="rubric_criteria")
    op.drop_table("rubric_criteria")
    op.drop_table("rubrics")


def downgrade() -> None:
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

    with op.batch_alter_table("courses") as batch:
        batch.drop_column("sync_status")

    op.drop_index("ix_level_attempts_user_level_created", table_name="level_attempts")
    op.drop_table("level_attempts")

    with op.batch_alter_table("user_level_progress") as batch:
        batch.drop_constraint("ck_user_level_progress_status", type_="check")
    op.execute("UPDATE user_level_progress SET status = 'completed' WHERE status = 'passed'")

    with op.batch_alter_table("course_levels") as batch:
        batch.drop_constraint("uq_course_levels_course_order", type_="unique")
