"""Catálogo de instructores en learning-paths (auditoría, Ciclo 5).

1. ``catalog_courses``: curso de un instructor con su borrador (JSON) y la versión publicada vigente.
2. ``catalog_course_versions``: contenido publicado e inmutable, una fila por versión.
3. ``catalog_enrollments``: inscripción de un estudiante, la versión que recibió y su copia en ``courses``.
4. ``certificate_reviews``: revisión del instructor antes de emitir el certificado de un curso de catálogo.

Solo agrega tablas (no destructiva). El downgrade las elimina con su contenido; las copias de los estudiantes
siguen en ``courses`` como cursos de origen ``catalog``.

Revision ID: 0019_learning_paths_catalog
Revises: 0018_learning_paths_consistency
Create Date: 2026-12-06
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0019_learning_paths_catalog"
down_revision: Union[str, Sequence[str], None] = "0018_learning_paths_consistency"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "catalog_courses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("owner_ref", sa.String(length=128), nullable=False),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("draft", sa.JSON(), nullable=False),
        sa.Column("published_version", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_catalog_courses_status"),
    )
    op.create_index("ix_catalog_courses_owner_ref", "catalog_courses", ["owner_ref"])

    op.create_table(
        "catalog_course_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "catalog_course_id",
            sa.String(length=36),
            sa.ForeignKey("catalog_courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("published_by", sa.String(length=128), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("catalog_course_id", "version", name="uq_catalog_course_versions"),
    )

    op.create_table(
        "catalog_enrollments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "catalog_course_id",
            sa.String(length=36),
            sa.ForeignKey("catalog_courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("catalog_course_id", "user_ref", name="uq_catalog_enrollments_user"),
        sa.UniqueConstraint("course_id", name="uq_catalog_enrollments_course"),
    )
    op.create_index("ix_catalog_enrollments_catalog_course_id", "catalog_enrollments", ["catalog_course_id"])
    op.create_index("ix_catalog_enrollments_user_ref", "catalog_enrollments", ["user_ref"])

    op.create_table(
        "certificate_reviews",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("course_id", sa.String(length=36), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "catalog_course_id",
            sa.String(length=36),
            sa.ForeignKey("catalog_courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_ref", sa.String(length=128), nullable=False),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("average_score", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("reviewer_ref", sa.String(length=128), nullable=True),
        sa.Column("certificate_code", sa.String(length=64), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_certificate_reviews_status"),
        sa.UniqueConstraint("course_id", name="uq_certificate_reviews_course"),
    )
    op.create_index("ix_certificate_reviews_user_ref", "certificate_reviews", ["user_ref"])
    op.create_index("ix_certificate_reviews_catalog_status", "certificate_reviews", ["catalog_course_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_certificate_reviews_catalog_status", table_name="certificate_reviews")
    op.drop_index("ix_certificate_reviews_user_ref", table_name="certificate_reviews")
    op.drop_table("certificate_reviews")
    op.drop_index("ix_catalog_enrollments_user_ref", table_name="catalog_enrollments")
    op.drop_index("ix_catalog_enrollments_catalog_course_id", table_name="catalog_enrollments")
    op.drop_table("catalog_enrollments")
    op.drop_table("catalog_course_versions")
    op.drop_index("ix_catalog_courses_owner_ref", table_name="catalog_courses")
    op.drop_table("catalog_courses")
