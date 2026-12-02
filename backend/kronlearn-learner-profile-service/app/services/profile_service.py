"""Motor de Motor de Perfilamiento (Perfilamiento y Diagnóstico Universal)."""

import json
import logging

from fastapi import HTTPException, status
from kronlearn_shared.ai import AIRoutingConfig, LLMGateway
from kronlearn_shared.contracts import CognitiveProfile, EmotionalBaseline, LearnerProfile
from kronlearn_shared.observability import get_trace_id
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.profile_repo import ProfileRepository
from app.schemas.profile import (
    DiagnosticAnswersRequest,
    ProfileFeedbackResponse,
    ProfileInitRequest,
    ProfileInitResponse,
    UpdateFromIARequest,
    age_to_band,
)

logger = logging.getLogger(__name__)


class _ScenarioItem(BaseModel):
    title: str
    description: str
    option_a: str
    option_b: str
    option_c: str


class _ScenariosEnvelope(BaseModel):
    scenarios: list[_ScenarioItem]


class ProfileAIService:
    """Motor de Perfilamiento y Diagnóstico Universal."""

    @staticmethod
    def _gateway() -> LLMGateway:
        settings = get_settings()
        routing = AIRoutingConfig.from_env(
            primary_provider=settings.LLM_PROVIDER or None,
            primary_model=settings.LLM_MODEL or None,
            primary_base_url=settings.LLM_BASE_URL or None,
            primary_api_key=settings.LLM_API_KEY or None,
            fallback_chain=settings.LLM_FALLBACK_CHAIN or None,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        return LLMGateway(routing=routing)

    @classmethod
    async def _generate_scenarios(cls, req: ProfileInitRequest, band: str) -> list[dict]:
        topic = req.target_topic

        def _fallback() -> _ScenariosEnvelope:
            return _ScenariosEnvelope(
                scenarios=[
                    _ScenarioItem(
                        title=f"Enfoque inicial en {topic}",
                        description=f"Al comenzar un tema nuevo de {topic}, ¿cómo prefieres dar el primer paso?",
                        option_a="Leer los fundamentos teóricos y definiciones clave",
                        option_b="Probar un ejemplo práctico guiado de inmediato",
                        option_c="Analizar un caso real y deducir las reglas",
                    ),
                    _ScenarioItem(
                        title=f"Resolución de bloqueos en {topic}",
                        description=f"Si te atascas con un concepto difícil de {topic}, ¿qué te ayuda más?",
                        option_a="Ver un esquema visual paso a paso",
                        option_b="Conversar o hacer preguntas hasta aclararlo",
                        option_c="Resolver ejercicios cortos incrementales",
                    ),
                    _ScenarioItem(
                        title=f"Ritmo y evaluación en {topic}",
                        description=f"¿Cómo prefieres validar que dominas {topic}?",
                        option_a="Cuestionarios rápidos de comprobación",
                        option_b="Construir un mini-proyecto o solución aplicada",
                        option_c="Explicar el concepto con mis propias palabras",
                    ),
                ]
            )

        messages = [
            {
                "role": "system",
                "content": (
                    "Eres el motor de Perfilamiento y Diagnóstico de KronLearn. "
                    "Genera 5 escenarios diagnósticos breves para evaluar conocimientos previos, estilo cognitivo y "
                    "preferencias del estudiante en el tema elegido. Devuelve JSON: "
                    '{"scenarios": [{"title": str, "description": str, "option_a": str, "option_b": str, "option_c": str}]}.'
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "topic": topic,
                        "age_band": band,
                        "prior_knowledge": req.prior_knowledge_level,
                        "goals": req.learning_goals,
                    },
                    ensure_ascii=False,
                ),
            },
        ]
        envelope = await cls._gateway().generate_structured(
            schema=_ScenariosEnvelope,
            messages=messages,
            fallback_fn=_fallback,
            capability="profiling_scenarios",
        )
        return [s.model_dump() for s in envelope.scenarios[:5]]

    @staticmethod
    def _verify_parental_consent_token(user_ref: str, token: str | None) -> bool:
        """Verifica criptográficamente un token HMAC `<user_ref>:<exp_ts>:<hex_sig>`."""
        if not token or ":" not in token:
            return False
        parts = token.strip().split(":")
        if len(parts) != 3:
            return False
        tok_user, exp_str, sig = parts
        if tok_user != user_ref:
            return False
        try:
            exp_ts = int(exp_str)
        except ValueError:
            return False
        import hashlib
        import hmac
        import os
        import time

        if exp_ts < int(time.time()):
            return False
        secret = (os.getenv("PARENTAL_CONSENT_SECRET") or os.getenv("PII_PSEUDONYM_SALT") or "kronlearn-parental-dev").encode("utf-8")
        expected = hmac.new(secret, f"{tok_user}:{exp_ts}".encode("utf-8"), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expected)

    @classmethod
    async def init_profile(cls, db: Session, user_ref: str, req: ProfileInitRequest) -> ProfileInitResponse:
        if req.age is not None and req.age < 14 and not cls._verify_parental_consent_token(user_ref, req.parental_consent_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Autorización parental válida requerida para menores de edad (GDPR Art. 8 / Ley 21.719)",
            )
        trace_id = get_trace_id()
        band = age_to_band(req.age)
        scenarios_data = await cls._generate_scenarios(req, band)

        learner = LearnerProfile(
            trace_id=trace_id,
            user_ref=user_ref,
            target_topic=req.target_topic,
            learning_goals=req.learning_goals,
            age=req.age,
            age_band=band,
            prior_knowledge_level=req.prior_knowledge_level,
            experience_summary=req.experience_summary,
            interests=req.interests,
            motivations=req.motivations,
            preferred_modalities=req.preferred_modalities,
            pace=req.pace,
            language=req.language,
        )

        from kronlearn_shared.security import FieldEncryptor

        enc = FieldEncryptor()
        enc_name = enc.encrypt_text(req.full_name) if req.full_name else None
        enc_country = enc.encrypt_text(req.country) if req.country else None

        record = ProfileRepository.upsert_profile_with_scenarios(
            db=db,
            user_ref=user_ref,
            full_name=enc_name,
            country=enc_country,
            age=req.age,
            age_band=band,
            target_topic=req.target_topic,
            prior_knowledge_level=req.prior_knowledge_level,
            pace=req.pace,
            profile_payload=learner.model_dump(mode="json"),
            scenarios_data=scenarios_data,
        )
        learner.profile_id = record.id
        record.profile_payload = learner.model_dump(mode="json")
        db.commit()
        db.refresh(record)

        return ProfileInitResponse(learner_profile=learner, scenarios=record.scenarios)  # type: ignore[arg-type]

    @classmethod
    async def submit_answers(
        cls, db: Session, user_ref: str, req: DiagnosticAnswersRequest
    ) -> ProfileFeedbackResponse:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil no inicializado")

        scenario_by_id = {s.id: s for s in record.scenarios}
        counts = {"A": 0, "B": 0, "C": 0}
        for ans in req.answers:
            sc = scenario_by_id.get(ans.scenario_id)
            if not sc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Escenario diagnóstico inválido: {ans.scenario_id}",
                )
            opt = ans.selected_option.upper()
            sc.selected_option = opt
            counts[opt] = counts.get(opt, 0) + 1

        # Inferir estilo cognitivo y ritmo sin hardcoding de liderazgo ni "Moderado" fijo
        if counts["B"] >= counts["A"] and counts["B"] >= counts["C"]:
            style = "kinesthetic"
            complexity = "project_based"
            analytical = "practical"
        elif counts["C"] > counts["A"]:
            style = "visual"
            complexity = "conceptual"
            analytical = "balanced"
        else:
            style = "reading_writing"
            complexity = "step_by_step"
            analytical = "analytical"

        learner = LearnerProfile(**record.profile_payload)
        learner.profile_id = record.id
        learner.trace_id = get_trace_id() or learner.trace_id
        learner.cognitive_profile = CognitiveProfile(
            learning_style=style,
            analytical_vs_practical=analytical,
            preferred_complexity=complexity,
            notes=f"Preferencia diagnóstica A={counts['A']}, B={counts['B']}, C={counts['C']}",
        )

        record.profile_payload = learner.model_dump(mode="json")
        outbox = ProfileRepository.update_profile_and_emit_outbox(
            db=db,
            record=record,
            event_type="profile.learner_profile_ready",
            trace_id=learner.trace_id,
            outbox_payload=learner.model_dump(mode="json"),
        )

        return ProfileFeedbackResponse(
            learner_profile=learner,
            diagnostic_summary=(
                f"Perfil completado para '{learner.target_topic}' (nivel {learner.prior_knowledge_level}, "
                f"enfoque {analytical} y ritmo {learner.pace})."
            ),
            recommended_starting_focus=learner.learning_goals,
            outbox_event_id=outbox.id,
        )

    @staticmethod
    def get_my_profile(db: Session, user_ref: str) -> LearnerProfile:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil no encontrado")
        return LearnerProfile(**record.profile_payload)

    @staticmethod
    def update_from_ia(db: Session, req: UpdateFromIARequest) -> LearnerProfile:
        record = ProfileRepository.get_by_user_ref(db, req.user_ref)
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil objetivo no encontrado")

        learner = LearnerProfile(**record.profile_payload)
        if req.prior_knowledge_level:
            learner.prior_knowledge_level = req.prior_knowledge_level
            record.prior_knowledge_level = req.prior_knowledge_level
        if req.pace:
            learner.pace = req.pace
            record.pace = req.pace
        if req.emotional_state:
            learner.emotional_baseline = EmotionalBaseline(state=req.emotional_state)  # type: ignore[arg-type]
        if req.additional_interests:
            learner.interests = list(dict.fromkeys(learner.interests + req.additional_interests))
        if req.notes:
            learner.cognitive_profile.notes = req.notes

        record.profile_payload = learner.model_dump(mode="json")
        ProfileRepository.update_profile_and_emit_outbox(
            db=db,
            record=record,
            event_type="profile.updated_from_ia",
            trace_id=get_trace_id(),
            outbox_payload=learner.model_dump(mode="json"),
        )
        return learner
