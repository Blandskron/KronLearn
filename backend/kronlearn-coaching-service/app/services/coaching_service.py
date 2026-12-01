"""Lógica de negocio de COACHING: acompañamiento emocional universal, feedback y fatiga."""

import json
import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.coaching_repo import CoachingRepository
from app.schemas.coaching import (
    ChatContinueRequest,
    ChatInitRequest,
    ChatResponse,
    CoachRequest,
    CoachResponse,
    FatigueEventRequest,
    FatigueEventResponse,
    FeedbackRequest,
    FeedbackResponse,
    apply_bias_guard,
)

logger = logging.getLogger(__name__)


class CoachingService:
    @staticmethod
    def _client():
        settings = get_settings()
        if not settings.OPENAI_API_KEY:
            return None
        from openai import AsyncOpenAI

        return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    @staticmethod
    def _detect_emotion_and_keypoints(text: str, topic: str) -> tuple[str, list[str]]:
        lower = text.lower()
        if any(w in lower for w in ("estres", "agobi", "cansad", "difícil", "dificil")):
            emotion = "estresado"
        elif any(w in lower for w in ("ansios", "nervios", "preocup")):
            emotion = "ansioso"
        elif any(w in lower for w in ("motivad", "emocionad", "genial", "logré", "logre")):
            emotion = "motivado"
        elif any(w in lower for w in ("frustrad", "no entiendo", "bloquead")):
            emotion = "frustrado"
        elif any(w in lower for w in ("tranquil", "calmad", "listo")):
            emotion = "calmado"
        else:
            emotion = "neutral"

        words = [w.strip(".,;:!?") for w in text.split() if len(w) > 4]
        key_points = [topic] + words[:2]
        return emotion, list(dict.fromkeys(key_points))[:3]

    @classmethod
    async def init_chat(cls, db: Session, user_ref: str, default_name: str, req: ChatInitRequest) -> ChatResponse:
        name = req.name or default_name
        ctx, is_new = CoachingRepository.get_or_create_context(db, user_ref, display_name=name, topic=req.topic)
        if is_new:
            reply = (
                f"¡Hola {ctx.display_name}! Soy COACHING, tu acompañante de aprendizaje. "
                f"¿Cómo te sientes hoy para avanzar en {ctx.current_topic}?"
            )
        else:
            reply = (
                f"¡Qué gusto verte de nuevo, {ctx.display_name}! "
                f"Retomemos {ctx.current_topic}. La última vez noté un estado '{ctx.emotional_state}'. ¿Cómo vas hoy?"
            )
        clean_reply, _ = apply_bias_guard(reply)
        CoachingRepository.append_turn_and_update_context(
            db, ctx, role="assistant", content=clean_reply, emotion=ctx.emotional_state, key_points=ctx.key_points
        )
        return ChatResponse(
            reply=clean_reply,
            emotion=ctx.emotional_state,  # type: ignore[arg-type]
            key_points=ctx.key_points,
            topic=ctx.current_topic,
        )

    @classmethod
    async def continue_chat(cls, db: Session, user_ref: str, req: ChatContinueRequest) -> ChatResponse:
        settings = get_settings()
        ctx, _ = CoachingRepository.get_or_create_context(db, user_ref, topic=req.topic)
        emotion, key_points = cls._detect_emotion_and_keypoints(req.message, ctx.current_topic)

        CoachingRepository.append_turn_and_update_context(
            db, ctx, role="user", content=req.message, emotion=emotion, key_points=key_points
        )

        recent = CoachingRepository.get_recent_turns(db, ctx.id, limit=6)
        reply: str | None = None
        client = cls._client()

        if client is not None:
            try:
                guardrails = (
                    f"Eres COACHING, acompañante empático de aprendizaje de {ctx.display_name} en el tema '{ctx.current_topic}'. "
                    f"Responde de forma breve, cercana y constructiva en español."
                )
                messages = [{"role": "system", "content": guardrails}]
                for t in recent:
                    messages.append({"role": t.role, "content": t.content})
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    temperature=settings.OPENAI_TEMPERATURE,
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    messages=messages,
                )
                reply = (resp.choices[0].message.content or "").strip()
            except Exception as exc:
                logger.warning("Fallo LLM en COACHING continue_chat: %s", exc)

        if not reply:
            if emotion in ("estresado", "frustrado", "ansioso"):
                reply = (
                    f"{ctx.display_name}, es completamente normal sentirte {emotion} al aprender {ctx.current_topic}. "
                    f"Dividamos el siguiente paso en algo pequeño y manejable."
                )
            else:
                reply = (
                    f"Excelente punto sobre {ctx.current_topic}, {ctx.display_name}. "
                    f"Sigamos consolidando tu avance paso a paso."
                )

        clean_reply, _ = apply_bias_guard(reply)
        CoachingRepository.append_turn_and_update_context(
            db, ctx, role="assistant", content=clean_reply, emotion=emotion, key_points=key_points
        )
        return ChatResponse(
            reply=clean_reply,
            emotion=emotion,  # type: ignore[arg-type]
            key_points=key_points,
            topic=ctx.current_topic,
        )

    @staticmethod
    def coach(db: Session, user_ref: str, req: CoachRequest) -> CoachResponse:
        raw_msg = (
            f"Enfócate hoy en una práctica concreta de {req.topic}. "
            + (f"Tu meta '{req.goal}' se logra con constancia diaria." if req.goal else "Cada avance suma.")
        )
        clean_msg, _ = apply_bias_guard(raw_msg)
        CoachingRepository.save_interaction(db, user_ref, context_type="coach", message=clean_msg)
        return CoachResponse(
            topic=req.topic,
            message=clean_msg,
            suggested_next_topics=[f"Práctica guiada de {req.topic}", f"Autoevaluación en {req.topic}"],
        )

    @staticmethod
    def submit_feedback(db: Session, user_ref: str, req: FeedbackRequest) -> FeedbackResponse:
        clean_msg, adjusted = apply_bias_guard(
            f"Sobre tu avance en {req.topic}: {req.summary}. Sigue reforzando con ejercicios prácticos."
        )
        CoachingRepository.save_interaction(
            db,
            user_ref=user_ref,
            module_id=req.module_id,
            context_type="feedback",
            message=clean_msg,
            metadata_json={"topic": req.topic, "bias_adjusted": adjusted},
        )
        return FeedbackResponse(module_id=req.module_id, feedback=clean_msg, bias_adjusted=adjusted)

    @staticmethod
    def get_feedback(db: Session, user_ref: str, module_id: str) -> FeedbackResponse:
        row = CoachingRepository.get_feedback_for_module(db, user_ref, module_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback no encontrado")
        return FeedbackResponse(
            module_id=module_id,
            feedback=row.message,
            bias_adjusted=bool(row.metadata_json.get("bias_adjusted", False)),
        )

    @staticmethod
    def evaluate_fatigue(db: Session, user_ref: str, req: FatigueEventRequest) -> FatigueEventResponse:
        suggest = req.minutes_active >= 45 or req.error_streak >= 3
        break_sec = 300 if suggest else 0
        if suggest:
            msg = (
                "Take a 5-minute break to recharge your focus."
                if req.language.startswith("en")
                else "Toma una pausa de 5 minutos para descansar tu mente y consolidar lo aprendido."
            )
        else:
            msg = (
                "You are at a healthy learning pace."
                if req.language.startswith("en")
                else "Mantienes un ritmo saludable de aprendizaje."
            )
        CoachingRepository.save_interaction(
            db,
            user_ref=user_ref,
            context_type="fatigue",
            message=msg,
            metadata_json={"minutes_active": req.minutes_active, "error_streak": req.error_streak},
        )
        return FatigueEventResponse(suggest_break=suggest, break_seconds=break_sec, message=msg)
