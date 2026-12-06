"""Modelos SQLAlchemy 2.0 unificados para Cursos, Niveles, Preguntas y Progreso."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    learning_outcomes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_catalog_seed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    # Sincronización de actividades con activities: synced, pending o failed.
    sync_status: Mapped[str] = mapped_column(String(16), nullable=False, default="synced", server_default="synced")
    generation_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    levels: Mapped[list["CourseLevel"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="CourseLevel.order_index"
    )


class CourseLevel(Base):
    __tablename__ = "course_levels"
    __table_args__ = (UniqueConstraint("course_id", "order_index", name="uq_course_levels_course_order"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    learning_objectives: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    passing_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    rubric_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    course: Mapped[Course] = relationship(back_populates="levels")
    questions: Mapped[list["LevelQuestion"]] = relationship(
        back_populates="level", cascade="all, delete-orphan"
    )


class LevelQuestion(Base):
    __tablename__ = "level_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    correct_option: Mapped[str] = mapped_column(String(4), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    level: Mapped[CourseLevel] = relationship(back_populates="questions")


class UserLevelProgress(Base):
    __tablename__ = "user_level_progress"
    __table_args__ = (
        UniqueConstraint("user_ref", "level_id", name="uq_user_level_progress"),
        CheckConstraint("status IN ('in_progress', 'passed')", name="ck_user_level_progress_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_progress")
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class LevelAttempt(Base):
    """Un intento corregido de un nivel (enfriamiento compartido entre réplicas y exportación ARCO)."""

    __tablename__ = "level_attempts"
    __table_args__ = (Index("ix_level_attempts_user_level_created", "user_ref", "level_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserCourseCompletion(Base):
    __tablename__ = "user_course_completions"
    __table_args__ = (UniqueConstraint("user_ref", "course_id", name="uq_user_course_completion"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    certificate_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


# ── Catálogo de instructores (auditoría learning-paths, Ciclo 5) ─────────────────────────────────────────────
# El instructor edita un borrador; publicar congela una versión inmutable. Cada estudiante inscrito recibe una
# copia propia (un ``Course`` con ``source=catalog``) de la versión vigente al inscribirse: editar y volver a
# publicar nunca altera los intentos ni el progreso ya registrados.


class CatalogCourse(Base):
    __tablename__ = "catalog_courses"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_catalog_courses_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    owner_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    # Niveles del borrador con sus preguntas y claves (puede estar incompleto hasta publicar).
    draft: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    published_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    versions: Mapped[list["CatalogCourseVersion"]] = relationship(
        back_populates="catalog_course", cascade="all, delete-orphan", order_by="CatalogCourseVersion.version"
    )


class CatalogCourseVersion(Base):
    """Contenido publicado e inmutable: lo que reciben los estudiantes que se inscriben mientras está vigente."""

    __tablename__ = "catalog_course_versions"
    __table_args__ = (UniqueConstraint("catalog_course_id", "version", name="uq_catalog_course_versions"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    catalog_course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("catalog_courses.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)
    published_by: Mapped[str] = mapped_column(String(128), nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    catalog_course: Mapped[CatalogCourse] = relationship(back_populates="versions")


class CatalogEnrollment(Base):
    __tablename__ = "catalog_enrollments"
    __table_args__ = (
        UniqueConstraint("catalog_course_id", "user_ref", name="uq_catalog_enrollments_user"),
        UniqueConstraint("course_id", name="uq_catalog_enrollments_course"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    catalog_course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("catalog_courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CertificateReview(Base):
    """Revisión del instructor antes de emitir el certificado de un curso de catálogo completado."""

    __tablename__ = "certificate_reviews"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_certificate_reviews_status"),
        UniqueConstraint("course_id", name="uq_certificate_reviews_course"),
        Index("ix_certificate_reviews_catalog_status", "catalog_course_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    catalog_course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("catalog_courses.id", ondelete="CASCADE"), nullable=False
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    # Nombre para el diploma, tomado del token del estudiante al completar (se borra con sus datos).
    student_name: Mapped[str] = mapped_column(String(255), nullable=False)
    average_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewer_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    certificate_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
