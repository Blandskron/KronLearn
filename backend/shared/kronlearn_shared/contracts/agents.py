"""Contratos estructurados versionados entre los 3 Agentes de IA de KronLearn."""

from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import Field, field_validator

from kronlearn_shared.contracts.base import KronLearnBaseModel, utc_now


class CognitiveProfile(KronLearnBaseModel):
    """Perfil cognitivo y de estilo de aprendizaje del estudiante."""

    learning_style: Literal["visual", "auditory", "reading_writing", "kinesthetic", "mixed"] = "mixed"
    analytical_vs_practical: Literal["analytical", "balanced", "practical"] = "balanced"
    attention_span_minutes: int = Field(default=20, ge=5, le=180)
    preferred_complexity: Literal["step_by_step", "conceptual", "project_based"] = "step_by_step"
    notes: str | None = None


class EmotionalBaseline(KronLearnBaseModel):
    """Estado emocional y motivacional inicial o actualizado."""

    state: Literal[
        "neutral",
        "motivado",
        "estresado",
        "triste",
        "calmado",
        "ansioso",
        "resiliente",
        "frustrado",
    ] = "neutral"
    confidence_level: float = Field(default=0.5, ge=0.0, le=1.0)
    fatigue_risk: Literal["low", "medium", "high"] = "low"


class LearnerProfile(KronLearnBaseModel):
    """Contrato emitido por Agente 1 (Perfilamiento y Diagnóstico)."""

    schema_version: str = "1.0.0"
    profile_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str | None = None
    user_ref: str = Field(..., min_length=1)
    target_topic: str = Field(..., min_length=2, description="Temática libre que el usuario desea aprender")
    learning_goals: list[str] = Field(..., min_length=1)
    age: int | None = Field(default=None, ge=5, le=120)
    age_band: Literal["child", "teen", "young_adult", "adult", "senior", "unspecified"] = "unspecified"
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] = "beginner"
    experience_summary: str | None = None
    interests: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    preferred_modalities: list[Literal["reading", "interactive", "quiz", "case_study", "project", "dialogue"]] = Field(
        default_factory=lambda: ["interactive", "quiz"]
    )
    pace: Literal["relaxed", "moderate", "intensive"] = "moderate"
    language: str = Field(default="es", min_length=2, max_length=10)
    cognitive_profile: CognitiveProfile = Field(default_factory=CognitiveProfile)
    emotional_baseline: EmotionalBaseline = Field(default_factory=EmotionalBaseline)
    # 1.1: `draft` hasta responder el diagnóstico; `diagnosed` después. Por defecto `diagnosed` para que los
    # perfiles que construyen otros servicios (por ejemplo, rutas sin diagnóstico) sigan validando.
    status: Literal["draft", "diagnosed"] = "diagnosed"
    updated_at: datetime = Field(default_factory=utc_now)


class RubricLevel(KronLearnBaseModel):
    """Nivel de logro dentro de un criterio de rúbrica."""

    label: str = Field(..., min_length=1)
    score: float = Field(..., ge=0.0, le=100.0)
    description: str = Field(..., min_length=1)


class RubricCriterion(KronLearnBaseModel):
    """Criterio individual evaluable dentro de una rúbrica."""

    criterion_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    weight: float = Field(..., gt=0.0, le=1.0)
    levels: list[RubricLevel] = Field(..., min_length=2)


class RubricSpec(KronLearnBaseModel):
    """Rúbrica dinámica generada por Agente 2 y consumida por Agente 3."""

    schema_version: str = "1.0.0"
    rubric_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(..., min_length=1)
    passing_threshold: float = Field(default=70.0, ge=0.0, le=100.0)
    evaluation_methodology: Literal["rubric_open", "quiz_auto", "mixed", "project_review"] = "mixed"
    criteria: list[RubricCriterion] = Field(..., min_length=1)

    @field_validator("criteria")
    @classmethod
    def validate_weights_sum(cls, v: list[RubricCriterion]) -> list[RubricCriterion]:
        total = sum(c.weight for c in v)
        if abs(total - 1.0) > 0.05:
            raise ValueError(f"La suma de pesos de los criterios debe ser ~1.0 (actual: {total:.2f})")
        return v


class ActivitySpec(KronLearnBaseModel):
    """Actividad adaptada dentro de un nivel."""

    activity_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(..., min_length=1)
    kind: Literal["lesson", "quiz", "case_study", "practice", "reflection", "debate"]
    instructions: str = Field(..., min_length=1)
    content_markdown: str | None = None
    estimated_minutes: int = Field(default=15, ge=1, le=240)
    rubric_id: str | None = None


class LevelSpec(KronLearnBaseModel):
    """Nivel dentro de un módulo del curso."""

    level_id: str = Field(default_factory=lambda: str(uuid4()))
    order: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    learning_objectives: list[str] = Field(..., min_length=1)
    activities: list[ActivitySpec] = Field(..., min_length=1)
    rubric: RubricSpec


class ModuleSpec(KronLearnBaseModel):
    """Módulo temático de un curso personalizado."""

    module_id: str = Field(default_factory=lambda: str(uuid4()))
    order: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    levels: list[LevelSpec] = Field(..., min_length=1)


class CourseBlueprint(KronLearnBaseModel):
    """Contrato emitido por Agente 2 (Diseño de Ruta de Aprendizaje)."""

    schema_version: str = "1.0.0"
    course_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str | None = None
    user_ref: str = Field(..., min_length=1)
    topic: str = Field(..., min_length=2)
    title: str = Field(..., min_length=2)
    description: str = Field(..., min_length=2)
    target_profile_id: str
    learning_outcomes: list[str] = Field(..., min_length=1)
    modules: list[ModuleSpec] = Field(..., min_length=1)
    glossary_terms: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class CriterionScore(KronLearnBaseModel):
    """Puntuación obtenida en un criterio específico de la rúbrica."""

    criterion_id: str
    criterion_name: str
    score: float = Field(..., ge=0.0, le=100.0)
    achieved_level: str
    justification: str


class RecommendedAdaptation(KronLearnBaseModel):
    """Señal de adaptación emitida por Agente 3 hacia Agentes 1 y 2."""

    action: Literal["none", "remedial_content", "accelerate", "change_modality", "suggest_break", "adjust_pace"]
    reason: str
    target_agent: Literal["profiling_engine", "curriculum_engine", "both"] = "curriculum_engine"
    suggested_focus_topics: list[str] = Field(default_factory=list)


class EvaluationAndAdaptationSignal(KronLearnBaseModel):
    """Contrato emitido por Agente 3 (Evaluación y Seguimiento)."""

    schema_version: str = "1.0.0"
    evaluation_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str | None = None
    user_ref: str = Field(..., min_length=1)
    course_id: str
    module_id: str
    level_id: str
    rubric_id: str
    overall_score: float = Field(..., ge=0.0, le=100.0)
    objective_met: bool
    criterion_scores: list[CriterionScore] = Field(..., min_length=1)
    strengths: list[str] = Field(default_factory=list)
    knowledge_gaps: list[str] = Field(default_factory=list)
    personalized_feedback: str = Field(..., min_length=1)
    detected_emotion: str | None = None
    adaptations: list[RecommendedAdaptation] = Field(default_factory=list)
    evaluated_at: datetime = Field(default_factory=utc_now)
