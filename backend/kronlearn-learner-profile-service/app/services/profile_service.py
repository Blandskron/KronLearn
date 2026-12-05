"""Motor de Perfilamiento: onboarding, diagnóstico, rectificación y vistas del perfil.

Reglas:
- Crear el perfil exige el consentimiento ``educational_profiling`` vigente y la edad mínima (``MIN_AGE``).
- Solo se guarda el tramo de edad (``age_band``); la edad exacta no se persiste ni sale del servicio.
- Si el usuario no consintió ``ai_external_processing``, el diagnóstico se genera solo con modelos locales.
- Estado: ``draft`` hasta responder todos los escenarios una vez; luego ``diagnosed``. Un perfil
  diagnosticado se corrige con ``PATCH /profile/me``; reiniciarlo exige ``restart=true``.
"""

import json
import logging

from kronlearn_shared.ai import AIRoutingConfig, LLMGateway
from kronlearn_shared.contracts import CognitiveProfile, LearnerProfile, ProfileSummaryContract
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.security import FieldEncryptor
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import problem
from app.core.metrics import PROFILES_DIAGNOSED, PROFILES_RECTIFIED, PROFILES_STARTED
from app.models.profile import LearnerProfileRecord
from app.repositories.profile_repo import ProfileRepository
from app.schemas.profile import (
    DiagnosticAnswersRequest,
    DiagnosticStateOut,
    ProfileFeedbackResponse,
    ProfileInitRequest,
    ProfileInitResponse,
    ProfileUpdateRequest,
    age_to_band,
)
from app.services.audit import audit
from app.services.consent_service import ConsentService

logger = logging.getLogger(__name__)

SCENARIO_COUNT = 3


class _ScenarioItem(BaseModel):
    title: str
    description: str
    option_a: str
    option_b: str
    option_c: str


class _ScenariosEnvelope(BaseModel):
    scenarios: list[_ScenarioItem]


def _fallback_scenarios(topic: str) -> list[_ScenarioItem]:
    return [
        _ScenarioItem(
            title=f"Primer paso en {topic}",
            description=f"Al comenzar un tema nuevo de {topic}, ¿cómo prefieres dar el primer paso?",
            option_a="Leer los fundamentos teóricos y definiciones clave",
            option_b="Probar un ejemplo práctico guiado de inmediato",
            option_c="Analizar un caso real y deducir las reglas",
        ),
        _ScenarioItem(
            title=f"Cuando te atascas en {topic}",
            description=f"Si un concepto de {topic} se te hace difícil, ¿qué te ayuda más?",
            option_a="Un esquema escrito paso a paso",
            option_b="Resolver ejercicios cortos que suben de dificultad",
            option_c="Un diagrama o ejemplo visual",
        ),
        _ScenarioItem(
            title=f"Demostrar lo aprendido en {topic}",
            description=f"¿Cómo prefieres comprobar que dominas {topic}?",
            option_a="Explicar el concepto con mis propias palabras",
            option_b="Construir un mini-proyecto o solución aplicada",
            option_c="Comparar casos y ver las diferencias",
        ),
    ]


def _encryptor() -> FieldEncryptor:
    return FieldEncryptor()


def _decrypt(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return _encryptor().decrypt_text(value)
    except Exception:  # noqa: BLE001 - un valor ilegible no debe impedir leer el resto del perfil
        logger.warning("No se pudo descifrar un campo del perfil (clave rotada o valor heredado)")
        return None


def _to_contract(record: LearnerProfileRecord) -> LearnerProfile:
    """Perfil tal como sale del servicio: sin edad exacta y con el estado actual."""
    payload = {**(record.profile_payload or {}), "age": None, "status": record.status, "profile_id": record.id}
    return LearnerProfile(**payload)


class ProfileAIService:
    @staticmethod
    def _gateway(*, external_allowed: bool) -> LLMGateway:
        settings = get_settings()
        routing = AIRoutingConfig.from_env(
            primary_provider=settings.LLM_PROVIDER or None,
            primary_model=settings.LLM_MODEL or None,
            primary_base_url=settings.LLM_BASE_URL or None,
            primary_api_key=settings.LLM_API_KEY or None,
            fallback_chain=settings.LLM_FALLBACK_CHAIN or None,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            privacy_mode=None if external_allowed else "strict-local",
        )
        return LLMGateway(routing=routing)

    @classmethod
    async def _generate_scenarios(cls, req: ProfileInitRequest, band: str, *, external_allowed: bool) -> list[dict]:
        topic = req.target_topic
        messages = [
            {
                "role": "system",
                "content": (
                    "Eres el motor de Perfilamiento y Diagnóstico de KronLearn. "
                    f"Genera exactamente {SCENARIO_COUNT} escenarios diagnósticos breves para conocer cómo prefiere "
                    "aprender el estudiante el tema elegido. Cada opción representa un enfoque: A teórico-escrito, "
                    "B práctico, C visual o por casos. Devuelve JSON: "
                    '{"scenarios": [{"title": str, "description": str, "option_a": str, "option_b": str, "option_c": str}]}.'
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {"topic": topic, "age_band": band, "prior_knowledge": req.prior_knowledge_level, "goals": req.learning_goals},
                    ensure_ascii=False,
                ),
            },
        ]
        envelope = await cls._gateway(external_allowed=external_allowed).generate_structured(
            schema=_ScenariosEnvelope,
            messages=messages,
            fallback_fn=lambda: _ScenariosEnvelope(scenarios=_fallback_scenarios(topic)),
            capability="profiling_scenarios",
        )
        # Siempre el mismo número de escenarios, venga del LLM o del respaldo.
        items = (envelope.scenarios + _fallback_scenarios(topic))[:SCENARIO_COUNT]
        return [s.model_dump() for s in items]

    @classmethod
    async def init_profile(
        cls, db: Session, user_ref: str, req: ProfileInitRequest, *, restart: bool = False
    ) -> ProfileInitResponse:
        settings = get_settings()
        if not ConsentService.has(db, user_ref, "educational_profiling"):
            raise problem(
                403,
                "consent_required",
                "Para crear tu perfil necesitamos tu consentimiento de perfilamiento educativo",
            )
        if req.age < settings.MIN_AGE:
            raise problem(
                403,
                "minimum_age",
                f"KronLearn requiere tener al menos {settings.MIN_AGE} años para crear un perfil",
            )
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is not None and record.status == "diagnosed" and not restart:
            raise problem(
                409,
                "profile_exists",
                "Ya tienes un perfil. Corrígelo desde tu perfil o reinícialo confirmando que perderás el diagnóstico",
            )

        external_allowed = ConsentService.has(db, user_ref, "ai_external_processing")
        band = age_to_band(req.age)
        scenarios = await cls._generate_scenarios(req, band, external_allowed=external_allowed)

        enc = _encryptor()
        learner = LearnerProfile(
            trace_id=get_trace_id(),
            user_ref=user_ref,
            target_topic=req.target_topic,
            learning_goals=req.learning_goals,
            age=None,
            age_band=band,
            prior_knowledge_level=req.prior_knowledge_level,
            experience_summary=req.experience_summary,
            interests=req.interests,
            motivations=req.motivations,
            preferred_modalities=req.preferred_modalities,
            pace=req.pace,
            language=req.language,
            status="draft",
        )
        if record is None:
            record = ProfileRepository.add(
                db, LearnerProfileRecord(user_ref=user_ref, target_topic=req.target_topic, status="draft")
            )
        record.full_name = enc.encrypt_text(req.full_name) if req.full_name else record.full_name
        record.country = enc.encrypt_text(req.country) if req.country else record.country
        record.age = None
        record.age_band = band
        record.target_topic = req.target_topic
        record.prior_knowledge_level = req.prior_knowledge_level
        record.pace = req.pace
        record.language = req.language[:16]
        record.status = "draft"
        learner.profile_id = record.id
        record.profile_payload = learner.model_dump(mode="json")
        ProfileRepository.replace_scenarios(record, scenarios)
        audit(db, actor_ref=user_ref, action="profile.restarted" if restart else "profile.created", resource_type="profile")
        db.commit()
        db.refresh(record)
        PROFILES_STARTED.inc(llm_mode="external" if external_allowed else "local", restart=str(restart).lower())
        return ProfileInitResponse(learner_profile=_to_contract(record), scenarios=record.scenarios)  # type: ignore[arg-type]

    @staticmethod
    def diagnostic_state(db: Session, user_ref: str) -> DiagnosticStateOut:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is None:
            raise problem(404, "profile_not_found", "Perfil no encontrado")
        scenarios = record.scenarios if record.status == "draft" else []
        return DiagnosticStateOut(status=record.status, scenarios=scenarios)  # type: ignore[arg-type]

    @staticmethod
    async def submit_answers(db: Session, user_ref: str, req: DiagnosticAnswersRequest) -> ProfileFeedbackResponse:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is None:
            raise problem(404, "profile_not_found", "Perfil no inicializado")
        if record.status != "draft":
            raise problem(409, "already_diagnosed", "El diagnóstico ya fue respondido")

        scenario_by_id = {s.id: s for s in record.scenarios}
        answered = [a.scenario_id for a in req.answers]
        if len(answered) != len(set(answered)) or set(answered) != set(scenario_by_id):
            raise problem(
                422,
                "incomplete_diagnostic",
                f"Responde cada uno de los {len(scenario_by_id)} escenarios exactamente una vez",
            )

        counts = {"A": 0, "B": 0, "C": 0}
        for ans in req.answers:
            scenario_by_id[ans.scenario_id].selected_option = ans.selected_option
            counts[ans.selected_option] += 1

        # A: teórico-escrito, B: práctico, C: visual o por casos. Empates: se prioriza lo práctico.
        if counts["B"] >= counts["A"] and counts["B"] >= counts["C"]:
            style, complexity, analytical = "kinesthetic", "project_based", "practical"
        elif counts["C"] > counts["A"]:
            style, complexity, analytical = "visual", "conceptual", "balanced"
        else:
            style, complexity, analytical = "reading_writing", "step_by_step", "analytical"

        learner = _to_contract(record)
        learner.trace_id = get_trace_id() or learner.trace_id
        learner.cognitive_profile = CognitiveProfile(
            learning_style=style,
            analytical_vs_practical=analytical,
            preferred_complexity=complexity,
            notes=f"Preferencias del diagnóstico: teórica {counts['A']}, práctica {counts['B']}, visual {counts['C']}",
        )
        learner.status = "diagnosed"
        record.status = "diagnosed"
        record.profile_payload = learner.model_dump(mode="json")
        audit(db, actor_ref=user_ref, action="profile.diagnosed", resource_type="profile")
        db.commit()
        PROFILES_DIAGNOSED.inc()

        focus = {
            "practical": "Empezar con ejercicios y un mini-proyecto guiado",
            "balanced": "Empezar con ejemplos visuales y casos reales",
            "analytical": "Empezar por los fundamentos explicados paso a paso",
        }[analytical]
        return ProfileFeedbackResponse(
            learner_profile=learner,
            diagnostic_summary=(
                f"Tu ruta de {learner.target_topic} se adaptará a un enfoque {analytical}, "
                f"con nivel {learner.prior_knowledge_level} y ritmo {learner.pace}."
            ),
            recommended_starting_focus=[focus, *learner.learning_goals],
        )

    @staticmethod
    def get_my_profile(db: Session, user_ref: str) -> LearnerProfile:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is None:
            raise problem(404, "profile_not_found", "Perfil no encontrado")
        return _to_contract(record)

    @staticmethod
    def get_summary(db: Session, user_ref: str) -> ProfileSummaryContract:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is None:
            raise problem(404, "profile_not_found", "Perfil no encontrado")
        return ProfileSummaryContract(
            user_ref=user_ref,
            target_topic=record.target_topic,
            language=record.language,
            prior_knowledge_level=record.prior_knowledge_level,  # type: ignore[arg-type]
            pace=record.pace,  # type: ignore[arg-type]
            status=record.status,  # type: ignore[arg-type]
        )

    @staticmethod
    def update_profile(db: Session, user_ref: str, req: ProfileUpdateRequest) -> LearnerProfile:
        record = ProfileRepository.get_by_user_ref(db, user_ref)
        if record is None:
            raise problem(404, "profile_not_found", "Perfil no encontrado")
        changes = req.model_dump(exclude_unset=True)
        if not changes:
            raise problem(422, "empty_update", "No hay cambios que aplicar")

        enc = _encryptor()
        # Nombre y país viven cifrados en columnas propias, no en el contrato del perfil.
        for column in ("full_name", "country"):
            if column in changes:
                value = changes.pop(column)
                setattr(record, column, enc.encrypt_text(value) if value else None)

        learner = _to_contract(record)
        for field, value in changes.items():
            setattr(learner, field, value)
        for column in ("target_topic", "prior_knowledge_level", "pace", "language"):
            if column in changes:
                setattr(record, column, changes[column])
        record.profile_payload = learner.model_dump(mode="json")
        audit(db, actor_ref=user_ref, action="profile.rectified", resource_type="profile")
        db.commit()
        db.refresh(record)
        PROFILES_RECTIFIED.inc()
        return _to_contract(record)

    @staticmethod
    def personal_data(record: LearnerProfileRecord) -> dict:
        """Datos del perfil para la exportación ARCO, con nombre y país descifrados."""
        return {
            "id": record.id,
            "status": record.status,
            "full_name": _decrypt(record.full_name),
            "country": _decrypt(record.country),
            "age_band": record.age_band,
            "target_topic": record.target_topic,
            "prior_knowledge_level": record.prior_knowledge_level,
            "pace": record.pace,
            "language": record.language,
            "learner_profile": _to_contract(record).model_dump(mode="json"),
            "diagnostic": [
                {"title": s.title, "description": s.description, "selected_option": s.selected_option}
                for s in sorted(record.scenarios, key=lambda s: s.order_index)
            ],
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }
