"""Modelos SQLAlchemy 2.0 del esquema unificado multi-temática de KronLearn."""

from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import false as sa_false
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
    user_ref: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_topic: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_band: Mapped[str] = mapped_column(String(32), default="unspecified", nullable=False)
    prior_knowledge_level: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    pace: Mapped[str] = mapped_column(String(32), default="moderate", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="es", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="draft", server_default="draft", nullable=False)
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
    # Sincronización de actividades con activities: synced, pending o failed (reintento interno).
    sync_status: Mapped[str] = mapped_column(String(16), default="synced", server_default="synced", nullable=False)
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


class CourseLevelRecord(UnifiedBase):
    """Nivel dentro de un módulo, asociado a una rúbrica."""

    __tablename__ = "course_levels"
    __table_args__ = (
        Index("idx_course_levels_order", "module_id", "order_index"),
        UniqueConstraint("course_id", "order_index", name="uq_course_levels_course_order"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    module_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=True
    )
    course_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # La rúbrica vive en el blueprint de curriculum (sin tabla propia desde 0018).
    rubric_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    learning_objectives: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    passing_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)

    module: Mapped[CourseModuleRecord] = relationship(back_populates="levels")
    activities: Mapped[list["CourseActivityRecord"]] = relationship(
        back_populates="level", cascade="all, delete-orphan"
    )


class CourseActivityRecord(UnifiedBase):
    """Actividad de aprendizaje adaptada dentro de un nivel."""

    __tablename__ = "course_activities"
    __table_args__ = (Index("ix_course_activities_course_level", "course_id", "level_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    extra_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    level: Mapped[CourseLevelRecord] = relationship(back_populates="activities")


class GlossaryTermRecord(UnifiedBase):
    """Términos de glosario contextuales por tema o curso."""

    __tablename__ = "glossary_terms"
    __table_args__ = (
        Index("idx_glossary_topic_term", "topic", "term"),
        UniqueConstraint("topic", "term", name="uq_glossary_topic_term"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=True
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    term: Mapped[str] = mapped_column(String(255), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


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


class UserFlashcardProgressRecord(UnifiedBase):
    """Progreso SM-2 de repaso espaciado por usuario y término de glosario."""

    __tablename__ = "user_flashcard_progress"
    __table_args__ = (
        UniqueConstraint("user_ref", "term_id", name="uq_user_flashcard_progress"),
        Index("ix_user_flashcard_progress_next_review", "user_ref", "next_review_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    term_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("glossary_terms.id", ondelete="CASCADE"), nullable=False
    )
    repetitions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5, nullable=False)
    next_review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class EvaluationRecord(UnifiedBase):
    """Evaluación y señal de adaptación emitida por Motor de Evaluación."""

    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    module_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    level_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rubric_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    objective_met: Mapped[bool] = mapped_column(Boolean, nullable=False)
    signal_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class EvaluationAppealRecord(UnifiedBase):
    """Solicitudes de revisión humana sobre evaluaciones automatizadas (GDPR Art. 22)."""

    __tablename__ = "evaluation_appeals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    evaluation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued_for_human_review", nullable=False)
    reviewer_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class PeerReviewRecord(UnifiedBase):
    """Revisión entre pares guiada por rúbrica asociada a una evaluación."""

    __tablename__ = "peer_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    evaluation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    reviewer_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    clarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    depth_score: Mapped[float] = mapped_column(Float, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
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


# ==============================================================================
# Tablas Operativas de Microservicios (Perfil, Currículo, Rutas, Evaluación,
# Coaching, Retos, Gamificación, Notificaciones y Certificados)
# ==============================================================================


class DiagnosticScenarioRecord(UnifiedBase):
    """Escenarios diagnósticos generados dinámicamente por perfil."""

    __tablename__ = "diagnostic_scenarios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("learner_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    selected_option: Mapped[str | None] = mapped_column(String(4), nullable=True)


class CourseBlueprintRecord(UnifiedBase):
    """Blueprint curricular completo emitido por kronlearn-curriculum-service."""

    __tablename__ = "course_blueprints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    profile_id: Mapped[str] = mapped_column(String(64), nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    blueprint_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CurriculumReviewRecord(UnifiedBase):
    """Revisión pedagógica de niveles y módulos."""

    __tablename__ = "curriculum_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_feedback: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class QuickTrainingRecord(UnifiedBase):
    """Práctica rápida de opción múltiple agnóstica a la temática."""

    __tablename__ = "quick_training"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, default="General", index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(String(500), nullable=False)
    option_b: Mapped[str] = mapped_column(String(500), nullable=False)
    option_c: Mapped[str] = mapped_column(String(500), nullable=False)
    option_d: Mapped[str] = mapped_column(String(500), nullable=False)
    correct_option: Mapped[str] = mapped_column(String(1), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class LevelQuestionRecord(UnifiedBase):
    """Preguntas asociadas a un nivel en kronlearn-learning-paths-service."""

    __tablename__ = "level_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_levels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    correct_option: Mapped[str] = mapped_column(String(4), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")


class UserLevelProgressRecord(UnifiedBase):
    """Progreso por nivel en kronlearn-learning-paths-service."""

    __tablename__ = "user_level_progress"
    __table_args__ = (
        UniqueConstraint("user_ref", "level_id", name="uq_user_lvl_progress"),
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


class LevelAttemptRecord(UnifiedBase):
    """Historial de intentos por nivel (enfriamiento entre intentos y exportación ARCO)."""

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


class UserCourseCompletionRecord(UnifiedBase):
    """Registro de finalización de curso y código de certificado."""

    __tablename__ = "user_course_completions"
    __table_args__ = (UniqueConstraint("user_ref", "course_id", name="uq_user_course_completion"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    certificate_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CatalogCourseRecord(UnifiedBase):
    """Curso del catálogo de un instructor: borrador editable y número de la versión publicada vigente."""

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
    draft: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    published_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CatalogCourseVersionRecord(UnifiedBase):
    """Contenido publicado e inmutable de un curso de catálogo."""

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


class CatalogEnrollmentRecord(UnifiedBase):
    """Inscripción de un estudiante: la versión que recibió y su copia en ``courses``."""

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


class CertificateReviewRecord(UnifiedBase):
    """Revisión del instructor previa al certificado de un curso de catálogo."""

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
    student_name: Mapped[str] = mapped_column(String(255), nullable=False)
    average_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewer_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    certificate_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DebatePromptRecord(UnifiedBase):
    """Debate comunitario agnóstico a la temática."""

    __tablename__ = "debate_prompts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class DebateAnswerRecord(UnifiedBase):
    """Respuesta de estudiante en un debate comunitario."""

    __tablename__ = "debate_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    prompt_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("debate_prompts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    author_name: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CoachingUserContextRecord(UnifiedBase):
    """Contexto conversacional y estado emocional del estudiante en coaching."""

    __tablename__ = "coaching_user_context"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False, default="Estudiante")
    current_topic: Mapped[str] = mapped_column(String(255), nullable=False, default="Aprendizaje General")
    emotional_state: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")
    key_points: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class CoachingConversationTurnRecord(UnifiedBase):
    """Historial de turnos de conversación de coaching."""

    __tablename__ = "coaching_conversation_turns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    context_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("coaching_user_context.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    emotion: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class CoachingInteractionRecord(UnifiedBase):
    """Registro de interacciones, feedback y fatiga en coaching."""

    __tablename__ = "coaching_interactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    module_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    context_type: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class ChallengeRecord(UnifiedBase):
    """Retos entre pares en kronlearn-challenges-service."""

    __tablename__ = "challenges"
    __table_args__ = (
        CheckConstraint("challenger_ref <> challenged_ref", name="ck_challenges_no_self_challenge"),
        CheckConstraint(
            "status IN ('sent', 'accepted', 'rejected', 'cancelled', 'completed')",
            name="ck_challenges_valid_status",
        ),
        Index("ix_challenges_created_at", "created_at"),
        Index("ix_challenges_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    challenger_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    challenged_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, default="Aprendizaje General")
    course_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    level_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="sent")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class ChallengeDuelScoreRecord(UnifiedBase):
    """Puntajes persistidos de duelos 1v1 para kronlearn-challenges-service y ligas semanales."""

    __tablename__ = "challenge_duel_scores"
    __table_args__ = (
        UniqueConstraint("challenge_id", "user_ref", name="uq_challenge_duel_scores_challenge_user"),
        CheckConstraint("correct_answers >= 0 AND total_questions >= 1", name="ck_challenge_duel_scores_bounds"),
        Index("ix_challenge_duel_scores_submitted_at", "submitted_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    pseudonym_handle: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserPointsRecord(UnifiedBase):
    """Saldo de puntos de gamificación por usuario (proyección del ledger points_transactions)."""

    __tablename__ = "user_points"

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True, index=True)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )
    # Preferencia del usuario: no aparecer en el ranking público ni en la liga semanal (migración 0014).
    hidden_from_leaderboard: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=sa_false()
    )


Index("ix_user_points_ranking", UserPointsRecord.total_points.desc(), UserPointsRecord.user_ref)


class PointsAwardRejectionRecord(UnifiedBase):
    """Otorgamiento interno rechazado (por ejemplo, por tope diario del emisor). Auditoría de abuso."""

    __tablename__ = "points_award_rejections"
    __table_args__ = (
        Index("ix_points_award_rejections_issuer_created", "issuer_service", "created_at"),
        Index("ix_points_award_rejections_user", "user_ref"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    issuer_service: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class PointsTransactionRecord(UnifiedBase):
    """Movimiento inmutable de puntos: origen, servicio emisor, delta pedido/aplicado e idempotencia."""

    __tablename__ = "points_transactions"
    __table_args__ = (
        UniqueConstraint(
            "issuer_service", "user_ref", "idempotency_key", name="uq_points_transactions_issuer_user_key"
        ),
        CheckConstraint("balance_after >= 0", name="ck_points_transactions_balance_non_negative"),
        Index("ix_points_transactions_user_created", "user_ref", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    delta_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    delta_applied: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="", server_default="")
    issuer_service: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserStreakRecord(UnifiedBase):
    """Racha de estudio por usuario; solo la actualizan eventos de estudio emitidos por servicios."""

    __tablename__ = "user_streaks"
    __table_args__ = (
        CheckConstraint("current_streak >= 0", name="ck_user_streaks_current_non_negative"),
        CheckConstraint("longest_streak >= current_streak", name="ck_user_streaks_longest_gte_current"),
        CheckConstraint("freezes_available >= 0", name="ck_user_streaks_freezes_non_negative"),
    )

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True)
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_study_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    freezes_available: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC", server_default="UTC")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserStudyDayRecord(UnifiedBase):
    """Día local con actividad de estudio registrada (evidencia de la racha)."""

    __tablename__ = "user_study_days"

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True)
    study_date: Mapped[date] = mapped_column(Date, primary_key=True)
    first_source: Mapped[str] = mapped_column(String(32), nullable=False)
    first_source_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserBadgeRecord(UnifiedBase):
    """Insignia obtenida por un usuario (una por código), con la transacción de puntos que la originó."""

    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_ref", "badge_code", name="uq_user_badges_user_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    badge_code: Mapped[str] = mapped_column(String(64), nullable=False)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    source_transaction_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("points_transactions.id", ondelete="SET NULL"), nullable=True
    )


class NotificationRecord(UnifiedBase):
    """Notificaciones de usuario en kronlearn-notifications-service."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_read_created", "user_ref", "is_read", "created_at"),
        Index("uq_notifications_issuer_user_idempotency", "issuer", "user_ref", "idempotency_key", unique=True),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=sa_false())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, server_default=func.now(), nullable=False
    )
    issuer: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CertificateRecord(UnifiedBase):
    """Certificados emitidos por kronlearn-certificates-service."""

    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    student_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    course_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    certificate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    pdf_url: Mapped[str | None] = mapped_column(String(512), nullable=True)


class CertificateCredentialRecord(UnifiedBase):
    """Metadatos académicos inmutables, integridad SHA-256, idempotencia y revocación."""

    __tablename__ = "certificate_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    certificate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("certificates.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    certificate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True, index=True)
    certificate_type: Mapped[str] = mapped_column(String(32), default="completion", nullable=False)
    discipline: Mapped[str | None] = mapped_column(String(128), nullable=True)
    difficulty_level: Mapped[str | None] = mapped_column(String(64), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="es", nullable=False)
    course_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    course_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    rubric_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rubric_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evaluation_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    competencies_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    issuer_name: Mapped[str] = mapped_column(String(128), default="KronLearn · BLANDSKRON", nullable=False)
    template_version: Mapped[str] = mapped_column(String(32), default="2.0.0", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="valid", nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(String(512), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    integrity_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pdf_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signature_hmac: Mapped[str | None] = mapped_column(String(128), nullable=True)
    credential_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class CertificateAuditEventRecord(UnifiedBase):
    """Trazabilidad de emisión, descarga, verificación y revocación de certificados."""

    __tablename__ = "certificate_audit_events"
    __table_args__ = (Index("idx_cert_audit_code_created", "certificate_code", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    certificate_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    actor_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class ConsentRecord(UnifiedBase):
    """Registro de consentimiento granular conforme a ISO/IEC TS 27560:2023."""

    __tablename__ = "consent_records"
    __table_args__ = (Index("idx_consent_user_purpose", "user_ref", "purpose", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_basis: Mapped[str] = mapped_column(String(64), nullable=False, default="consent")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="granted")
    evidence_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DSARRequestRecord(UnifiedBase):
    """Registro auditable de solicitudes de derechos ARCO/ARCOP (export/delete/rectify)."""

    __tablename__ = "dsar_requests"
    __table_args__ = (Index("idx_dsar_user_type", "user_ref", "request_type", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PrivacyAuditLogRecord(UnifiedBase):
    """Registro inmutable de auditoría de privacidad sin PII en claro."""

    __tablename__ = "privacy_audit_logs"
    __table_args__ = (Index("idx_privacy_audit_action", "action", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    actor_ref_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserIdentityRecord(UnifiedBase):
    """Mapeo canónico de identidad KronIAM (iss, sub) -> user_ref, sin enlazar nunca por correo."""

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint("issuer", "subject", name="uq_user_identities_issuer_subject"),
        UniqueConstraint("user_ref", name="uq_user_identities_user_ref"),
        UniqueConstraint("legacy_user_ref", name="uq_user_identities_legacy_user_ref"),
        Index("ix_user_identities_org", "organization_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(128), nullable=False)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    organization_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    legacy_user_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )
