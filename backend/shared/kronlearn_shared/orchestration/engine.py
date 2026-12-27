"""Orquestador Multi-Agente (Agente 1 <-> Agente 2 <-> Agente 3) con trazabilidad."""

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Awaitable, Callable
from uuid import uuid4

from pydantic import Field

from kronlearn_shared.contracts import (
    CourseBlueprint,
    EvaluationAndAdaptationSignal,
    KronLearnBaseModel,
    LearnerProfile,
    RubricSpec,
)
from kronlearn_shared.contracts.base import utc_now


class AITraceEntry(KronLearnBaseModel):
    """Registro de trazabilidad por cada invocación de Agente IA."""

    trace_id: str
    agent_name: str
    user_ref: str
    model_name: str = "deterministic-fallback"
    prompt_version: str = "v1"
    latency_ms: int = 0
    schema_valid: bool = True
    fallback_used: bool = False
    timestamp: str = Field(default_factory=lambda: utc_now().isoformat())


class RecalibrationRequest(KronLearnBaseModel):
    """Contrato para recalibración dinámica de ruta en Agente 2."""

    learner_profile: LearnerProfile
    evaluation_signal: EvaluationAndAdaptationSignal


class OrchestratedJourneyResult(KronLearnBaseModel):
    """Resultado completo de un ciclo orquestado Agente 1 -> 2 -> 3 -> Adaptación."""

    trace_id: str
    learner_profile: LearnerProfile
    course_blueprint: CourseBlueprint
    evaluation_signal: EvaluationAndAdaptationSignal | None = None
    adapted_profile: LearnerProfile | None = None
    recalibrated_course: CourseBlueprint | None = None
    traces: list[AITraceEntry] = Field(default_factory=list)


@dataclass
class AgentAdapters:
    """Adaptadores asíncronos (HTTP o directos) hacia los 3 Agentes y servicios."""

    design_course: Callable[[LearnerProfile, str], Awaitable[CourseBlueprint]]
    evaluate_submission: Callable[
        [LearnerProfile, CourseBlueprint, RubricSpec, str, str], Awaitable[EvaluationAndAdaptationSignal]
    ]
    update_profile_from_signal: Callable[[LearnerProfile, EvaluationAndAdaptationSignal, str], Awaitable[LearnerProfile]]
    recalibrate_course: Callable[[LearnerProfile, EvaluationAndAdaptationSignal, str], Awaitable[CourseBlueprint]]
    materialize_course: Callable[[CourseBlueprint, str], Awaitable[None]] | None = None
    notify_user: Callable[[str, str, dict, str], Awaitable[None]] | None = None


@dataclass
class AgentOrchestrator:
    """Coordina el flujo cerrado Agente 1 -> Agente 2 -> Agente 3 -> Retroalimentación."""

    adapters: AgentAdapters
    traces: deque[AITraceEntry] = field(default_factory=lambda: deque(maxlen=1000))

    async def _run_traced(self, trace_id: str, agent_name: str, user_ref: str, coro):
        t0 = time.perf_counter()
        try:
            result = await coro
            elapsed = int((time.perf_counter() - t0) * 1000)
            self.traces.append(
                AITraceEntry(
                    trace_id=trace_id,
                    agent_name=agent_name,
                    user_ref=user_ref,
                    latency_ms=elapsed,
                    schema_valid=True,
                )
            )
            return result
        except Exception:
            elapsed = int((time.perf_counter() - t0) * 1000)
            self.traces.append(
                AITraceEntry(
                    trace_id=trace_id,
                    agent_name=agent_name,
                    user_ref=user_ref,
                    latency_ms=elapsed,
                    schema_valid=False,
                )
            )
            raise

    async def start_journey(self, profile: LearnerProfile) -> tuple[CourseBlueprint, list[AITraceEntry]]:
        """Flujo 3.1: Agente 1 (LearnerProfile) -> Agente 2 (CourseBlueprint) -> Materialización."""
        trace_id = profile.trace_id or str(uuid4())
        profile.trace_id = trace_id

        blueprint = await self._run_traced(
            trace_id,
            "curriculum_engine_design",
            profile.user_ref,
            self.adapters.design_course(profile, trace_id),
        )
        if self.adapters.materialize_course:
            await self.adapters.materialize_course(blueprint, trace_id)
        if self.adapters.notify_user:
            await self.adapters.notify_user(
                profile.user_ref,
                "course_designed",
                {"course_id": blueprint.course_id, "topic": blueprint.topic, "title": blueprint.title},
                trace_id,
            )
        return blueprint, list(self.traces)

    async def evaluate_and_adapt(
        self,
        profile: LearnerProfile,
        blueprint: CourseBlueprint,
        submission_text: str,
        level_index: int = 0,
        module_index: int = 0,
    ) -> OrchestratedJourneyResult:
        """Flujo 3.2 y 3.3: Agente 2 -> Agente 3 -> Retroalimentación hacia Agentes 1 y 2."""
        trace_id = profile.trace_id or blueprint.trace_id or str(uuid4())
        if module_index < 0 or module_index >= len(blueprint.modules):
            raise IndexError(f"module_index fuera de rango: {module_index}")
        mod = blueprint.modules[module_index]
        if level_index < 0 or level_index >= len(mod.levels):
            raise IndexError(f"level_index fuera de rango: {level_index}")
        target_level = mod.levels[level_index]

        signal = await self._run_traced(
            trace_id,
            "evaluation_engine_evaluate",
            profile.user_ref,
            self.adapters.evaluate_submission(profile, blueprint, target_level.rubric, submission_text, trace_id),
        )

        needs_adaptation = any(a.action != "none" for a in signal.adaptations)
        adapted_profile: LearnerProfile | None = None
        recalibrated_course: CourseBlueprint | None = None

        if needs_adaptation:
            adapted_profile = await self._run_traced(
                trace_id,
                "profiling_engine_adapt",
                profile.user_ref,
                self.adapters.update_profile_from_signal(profile, signal, trace_id),
            )
            recalibrated_course = await self._run_traced(
                trace_id,
                "curriculum_engine_recalibrate",
                profile.user_ref,
                self.adapters.recalibrate_course(adapted_profile, signal, trace_id),
            )
            if self.adapters.notify_user:
                adapt_reason = next(
                    (a.reason for a in signal.adaptations if a.action != "none"),
                    signal.adaptations[0].reason if signal.adaptations else "",
                )
                await self.adapters.notify_user(
                    profile.user_ref,
                    "route_adapted",
                    {"course_id": recalibrated_course.course_id, "reason": adapt_reason},
                    trace_id,
                )

        return OrchestratedJourneyResult(
            trace_id=trace_id,
            learner_profile=profile,
            course_blueprint=blueprint,
            evaluation_signal=signal,
            adapted_profile=adapted_profile,
            recalibrated_course=recalibrated_course,
            traces=list(self.traces),
        )
