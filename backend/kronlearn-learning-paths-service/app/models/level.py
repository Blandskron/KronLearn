"""Modelos SQLAlchemy 2.0 unificados para Cursos, Niveles, Preguntas y Progreso."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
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
    generation_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    levels: Mapped[list["CourseLevel"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="CourseLevel.order_index"
    )


class CourseLevel(Base):
    __tablename__ = "course_levels"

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
    __table_args__ = (UniqueConstraint("user_ref", "level_id", name="uq_user_level_progress"),)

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
