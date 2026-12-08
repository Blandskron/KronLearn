"""Integridad de evaluación en learning-paths (auditoría, Ciclo 0).

1. Rebaraja las opciones de las preguntas existentes. El banco de plantillas guardaba la misma clave
   (A, B, C, D, A, B, C, D, A, B) en todos los niveles de todos los cursos, así que bastaba aprenderla una
   vez para aprobar cualquier nivel. Se conserva el texto de cada opción y su corrección; cambian las letras.
2. Marca el origen de cada curso en ``generation_metadata.source`` (``blueprint`` si algún nivel tiene
   rúbrica, ``authoring`` si no), que decide si el curso otorga puntos y certificado.

Es una migración de datos: no cambia el esquema. El downgrade no restaura el orden anterior (era predecible
y no tiene valor). Con ``--sql`` (sin conexión) no emite nada, porque el barajado necesita leer las filas.

Revision ID: 0017_level_question_integrity
Revises: 0016_drop_orphan_tables
Create Date: 2026-12-05
"""

import secrets
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import context, op

revision: str = "0017_level_question_integrity"
down_revision: Union[str, Sequence[str], None] = "0016_drop_orphan_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_questions = sa.table(
    "level_questions",
    sa.column("id", sa.String),
    sa.column("options", sa.JSON),
    sa.column("correct_option", sa.String),
)
_courses = sa.table("courses", sa.column("id", sa.String), sa.column("generation_metadata", sa.JSON))
_levels = sa.table("course_levels", sa.column("course_id", sa.String), sa.column("rubric_id", sa.String))


def _shuffle(options: dict, correct: str) -> tuple[dict, str]:
    letters = sorted(options)
    texts = [options[k] for k in letters]
    right = options.get(correct)
    secrets.SystemRandom().shuffle(texts)
    shuffled = dict(zip(letters, texts, strict=True))
    new_correct = next((k for k, v in shuffled.items() if v == right), correct)
    return shuffled, new_correct


def upgrade() -> None:
    if context.is_offline_mode():
        return
    bind = op.get_bind()

    for row in bind.execute(sa.select(_questions.c.id, _questions.c.options, _questions.c.correct_option)).all():
        options = row.options if isinstance(row.options, dict) else {}
        correct = (row.correct_option or "").strip().upper()
        if len(options) < 2 or correct not in options:
            continue
        shuffled, new_correct = _shuffle(options, correct)
        bind.execute(
            sa.update(_questions)
            .where(_questions.c.id == row.id)
            .values(options=shuffled, correct_option=new_correct)
        )

    with_rubric = {
        r.course_id
        for r in bind.execute(sa.select(_levels.c.course_id).where(_levels.c.rubric_id.is_not(None))).all()
    }
    for row in bind.execute(sa.select(_courses.c.id, _courses.c.generation_metadata)).all():
        meta = dict(row.generation_metadata) if isinstance(row.generation_metadata, dict) else {}
        if meta.get("source"):
            continue
        meta["source"] = "blueprint" if row.id in with_rubric else "authoring"
        bind.execute(sa.update(_courses).where(_courses.c.id == row.id).values(generation_metadata=meta))


def downgrade() -> None:
    """Sin cambios de esquema; el orden anterior de las opciones no se restaura."""
