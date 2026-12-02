"""Modelos SQLAlchemy 2.0 del esquema unificado multi-temática de KronLearn."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class UnifiedBase(DeclarativeBase):
    """Base declarativa única para el esquema unificado de KronLearn."""


class LearnerProfileRecord(UnifiedBase):
    """Perfil de aprendizaje universal emitido y actualizado por Motor de Perfilamiento."""

    __tablename__ = "learner_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    target_topic: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_band: Mapped[str] = mapped_column(String(32), default="unspecified", nullable=False)
    prior_knowledge_level: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    pace: Mapped[str] = mapped_column(String(32), default="moderate", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="es", nullable=False)
    profile_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    courses: Mapped[list["CourseRecord"]] = relationship(back_populates="profile")


class CourseRecord(UnifiedBase):
    """Curso personalizado universal generado por Motor Curricular."""

    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("learner_profiles.id", ondelete="SET NULL"), nullable=True
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    learning_outcomes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_catalog_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    parent_course_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    generation_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    profile: Mapped[LearnerProfileRecord | None] = relationship(back_populates="courses")
    modules: Mapped[list["CourseModuleRecord"]] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )


class CourseModuleRecord(UnifiedBase):
    """Módulo dentro de un curso personalizado."""

    __tablename__ = "course_modules"
    __table_args__ = (Index("idx_course_modules_order", "course_id", "order_index"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    course: Mapped[CourseRecord] = relationship(back_populates="modules")
    levels: Mapped[list["CourseLevelRecord"]] = relationship(
        back_populates="module", cascade="all, delete-orphan"
    )


class RubricRecord(UnifiedBase):
    """Rúbrica dinámica generada por Motor Curricular y evaluada por Motor de Evaluación."""

    __tablename__ = "rubrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    passing_threshold: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)
    evaluation_methodology: Mapped[str] = mapped_column(String(64), default="mixed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    criteria: Mapped[list["RubricCriterionRecord"]] = relationship(
        back_populates="rubric", cascade="all, delete-orphan"
    )


class RubricCriterionRecord(UnifiedBase):
    """Criterio evaluable dentro de una rúbrica."""

    __tablename__ = "rubric_criteria"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    rubric_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("rubrics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    levels_spec: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    rubric: Mapped[RubricRecord] = relationship(back_populates="criteria")


class CourseLevelRecord(UnifiedBase):
    """Nivel dentro de un módulo, asociado a una rúbrica."""

    __tablename__ = "course_levels"
    __table_args__ = (Index("idx_course_levels_order", "module_id", "order_index"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    module_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=False
    )
    rubric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("rubrics.id", ondelete="SET NULL"), nullable=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    learning_objectives: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    module: Mapped[CourseModuleRecord] = relationship(back_populates="levels")
    activities: Mapped[list["CourseActivityRecord"]] = relationship(
        back_populates="level", cascade="all, delete-orphan"
    )


class CourseActivityRecord(UnifiedBase):
    """Actividad de aprendizaje adaptada dentro de un nivel."""

    __tablename__ = "course_activities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    extra_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    level: Mapped[CourseLevelRecord] = relationship(back_populates="activities")


class GlossaryTermRecord(UnifiedBase):
    """Términos de glosario contextuales por tema o curso."""

    __tablename__ = "glossary_terms"
    __table_args__ = (Index("idx_glossary_topic_term", "topic", "term"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=True
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    term: Mapped[str] = mapped_column(String(255), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserCourseProgressRecord(UnifiedBase):
    """Progreso agregado de un usuario en un curso/nivel."""

    __tablename__ = "user_course_progress"
    __table_args__ = (UniqueConstraint("user_ref", "level_id", name="uq_user_level_progress"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="not_started", nullable=False)
    mastery_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class UserActivityProgressRecord(UnifiedBase):
    """Progreso granular por actividad."""

    __tablename__ = "user_activity_progress"
    __table_args__ = (UniqueConstraint("user_ref", "activity_id", name="uq_user_activity_progress"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    activity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_activities.id", ondelete="CASCADE"), nullable=False
    )
    progress_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    artifacts: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class EvaluationRecord(UnifiedBase):
    """Evaluación y señal de adaptación emitida por Motor de Evaluación."""

    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False
    )
    rubric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("rubrics.id", ondelete="SET NULL"), nullable=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    objective_met: Mapped[bool] = mapped_column(Boolean, nullable=False)
    signal_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class AITraceRecord(UnifiedBase):
    """Trazabilidad de ejecuciones de los 3 Agentes de IA."""

    __tablename__ = "ai_traces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_ref: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    schema_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class OutboxEventRecord(UnifiedBase):
    """Outbox transaccional para orquestación asíncrona entre servicios/agentes."""

    __tablename__ = "outbox_events"
    __table_args__ = (Index("idx_outbox_pending", "status", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(128), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AIProviderConfigRecord(UnifiedBase):
    """Configuración dinámica de proveedores y modelos de IA (sin secretos en claro)."""

    __tablename__ = "ai_provider_configs"
    __table_args__ = (Index("idx_ai_provider_cap_prio", "capability", "is_active", "priority"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    capability: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(32), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    api_key_env_var: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rate_limit_rpm: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
