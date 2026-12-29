"""Lógica de negocio desacoplada para Retos Universales y Duelos 1v1."""

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import os
import time

from fastapi import HTTPException, status
from kronlearn_shared.contracts import (
    CourseRefContract,
    NotificationSendContract,
    PointsAwardContract,
    gamification_url,
    learning_paths_url,
    profile_url,
)
from kronlearn_shared.http import InternalServiceClient, send_notification
from kronlearn_shared.security import AuthUser, aresolve_internal_auth, pseudonymize_ref, resolve_internal_api_key
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.challenge_repository import ChallengeRepository
from app.schemas.challenge import (
    AvailableChallengesOut,
    ChallengeDuelScoreOut,
    ChallengeScoreSubmitIn,
    ChallengeSendIn,
    WeeklyLeagueEntryOut,
)

logger = logging.getLogger(__name__)

_TOPIC_MAX_IN_MESSAGE = 120
_STATUS_MESSAGES = {
    "accepted": "Aceptaron tu reto sobre «{topic}».",
    "rejected": "Rechazaron tu reto sobre «{topic}».",
    "cancelled": "Se canceló el reto sobre «{topic}».",
}


def _short_topic(topic: str) -> str:
    topic = (topic or "").strip() or "un tema"
    return topic if len(topic) <= _TOPIC_MAX_IN_MESSAGE else topic[: _TOPIC_MAX_IN_MESSAGE - 1].rstrip() + "…"


def _duel_result_message(topic: str, *, is_tie: bool, recipient_won: bool) -> str:
    if is_tie:
        return f"El duelo sobre «{topic}» terminó en empate."
    if recipient_won:
        return f"Ganaste el duelo sobre «{topic}»."
    return f"El duelo sobre «{topic}» terminó: esta vez ganó tu rival."


class ChallengeService:
    _http_client: InternalServiceClient = InternalServiceClient(timeout_seconds=6.0)

    @classmethod
    async def aclose_http_client(cls) -> None:
        await cls._http_client.aclose()

    SERVICE_NAME = "challenges"
    HIDDEN_HANDLES_TTL_SECONDS = 60.0
    # (vence_en, handles): última lista conocida de quienes pidieron no aparecer en rankings.
    _hidden_handles_cache: tuple[float, frozenset[str]] | None = None

    @classmethod
    def _internal_api_key(cls, settings) -> str:
        raw_internal = getattr(settings, "INTERNAL_API_KEYS", "") or os.getenv("INTERNAL_API_KEYS", "")
        return resolve_internal_api_key(
            raw_internal, cls.SERVICE_NAME, legacy_token=getattr(settings, "IA_CHALLENGES_TOKEN", "")
        )

    @classmethod
    async def _internal_auth(cls, settings) -> tuple[str | None, str | None]:
        raw_internal = getattr(settings, "INTERNAL_API_KEYS", "") or os.getenv("INTERNAL_API_KEYS", "")
        return await aresolve_internal_auth(
            raw_internal, cls.SERVICE_NAME, legacy_token=getattr(settings, "IA_CHALLENGES_TOKEN", "")
        )

    @classmethod
    async def _award_duel_points(
        cls,
        *,
        challenge_id: str,
        score_rows: list,
        winner_handle: str | None,
        is_tie: bool,
    ) -> None:
        settings = get_settings()
        svc_token, api_key = await cls._internal_auth(settings)
        if not svc_token and not api_key:
            logger.warning("XP de duelo omitida: sin credenciales internas configuradas")
            return

        for item in score_rows:
            points = 25 if is_tie else (50 if item.pseudonym_handle == winner_handle else 25)
            reason = (
                f"Empate en duelo 1v1 ({challenge_id})"
                if is_tie
                else (
                    f"Victoria en duelo 1v1 ({challenge_id})"
                    if item.pseudonym_handle == winner_handle
                    else f"Participación en duelo 1v1 ({challenge_id})"
                )
            )
            award = PointsAwardContract(
                user_ref=item.user_ref,
                points=points,
                reason=reason,
                source="duel_result",
                source_ref=challenge_id,
                idempotency_key=f"challenge-duel:{challenge_id}:{item.user_ref}",
            )
            # Reintentos seguros: gamification deduplica por (emisor, usuario, idempotency_key).
            res = await cls._http_client.post_json(
                gamification_url(settings.GAMIFICATION_URL, "award"),
                payload=award.model_dump(mode="json"),
                token=svc_token,
                api_key=api_key,
                default={},
                retries=2,
            )
            if not res.ok:
                logger.warning(
                    "Error otorgando XP en gamification (challenge_id=%s, status=%s, error=%s)",
                    challenge_id,
                    res.status_code,
                    res.error,
                )

    @classmethod
    async def _send_notification(
        cls,
        *,
        user_ref: str,
        notif_type: str,
        payload: dict,
        idempotency_key: str,
    ) -> None:
        """Aviso según NotificationSendContract. Nombra al otro participante por su handle, nunca por su user_ref."""
        settings = get_settings()
        svc_token, api_key = await cls._internal_auth(settings)
        if not svc_token and not api_key:
            logger.warning("Notificación '%s' omitida: sin credenciales internas configuradas", notif_type)
            return
        try:
            notification = NotificationSendContract(
                user_ref=user_ref, type=notif_type, payload=payload, idempotency_key=idempotency_key
            )
        except ValidationError as exc:
            # El reto ya está guardado: un aviso fuera de contrato se descarta sin revertirlo.
            logger.error("Notificación '%s' fuera de contrato, no enviada: %s", notif_type, exc.errors(include_input=False))
            return
        await send_notification(
            cls._http_client, settings.NOTIFICATIONS_URL, notification, token=svc_token, api_key=api_key
        )

    @classmethod
    async def get_available(cls, user: AuthUser) -> AvailableChallengesOut:
        settings = get_settings()
        token = user.raw_token or ""

        profile_res, courses_res = await asyncio.gather(
            cls._http_client.get_json(
                profile_url(settings.PROFILE_URL, "summary_me"),
                token=token,
                default={},
            ),
            cls._http_client.get_json(
                learning_paths_url(settings.LEVELS_URL, "me"),
                token=token,
                default=[],
            ),
        )
        profile_data = profile_res.data if isinstance(profile_res.data, dict) else {}
        topic = profile_data.get("target_topic") or "Aprendizaje General"
        # Solo la referencia del curso: el progreso por nivel no sale de learning-paths hacia challenges.
        courses = [
            CourseRefContract(course_id=c["course_id"], title=c["title"], topic=c["topic"])
            for c in (courses_res.data if isinstance(courses_res.data, list) else [])
            if isinstance(c, dict) and {"course_id", "title", "topic"} <= c.keys()
        ]
        return AvailableChallengesOut(topic=topic, courses=courses)

    @classmethod
    async def send_challenge(cls, db: Session, user: AuthUser, data: ChallengeSendIn):
        if data.challenged_ref == user.user_ref:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes retarte a ti mismo")

        existing = ChallengeRepository.find_pending_duplicate(
            db, user.user_ref, data.challenged_ref, data.topic
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un reto pendiente con este usuario sobre el mismo tema",
            )

        challenge = ChallengeRepository.create(db, user.user_ref, data)
        await cls._send_notification(
            user_ref=data.challenged_ref,
            notif_type="challenge_received",
            idempotency_key=f"challenge:{challenge.id}:received",
            payload={
                "message": f"Te retaron a un duelo sobre «{_short_topic(challenge.topic)}».",
                "challenge_id": challenge.id,
                "challenger_handle": pseudonymize_ref(user.user_ref),
                "topic": challenge.topic,
            },
        )
        return challenge

    @classmethod
    async def update_status(cls, db: Session, user: AuthUser, challenge_id: str, new_status: str):
        row = ChallengeRepository.get_by_id(db, challenge_id, for_update=True)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reto no encontrado")
        if user.user_ref not in (row.challenger_ref, row.challenged_ref):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para modificar este reto")

        allowed_transitions = {
            "sent": {"accepted", "rejected", "cancelled"},
            "accepted": {"completed"},
            "rejected": set(),
            "cancelled": set(),
            "completed": set(),
        }
        if new_status not in allowed_transitions.get(row.status, set()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Transición de estado inválida: {row.status} -> {new_status}",
            )
        if row.status == "sent" and new_status in ("accepted", "rejected") and user.user_ref != row.challenged_ref:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el usuario retado puede aceptar o rechazar el reto",
            )
        if row.status == "sent" and new_status == "cancelled" and user.user_ref != row.challenger_ref:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el usuario retador puede cancelar un reto enviado",
            )

        updated = ChallengeRepository.update_status(db, row, new_status)
        recipient = row.challenged_ref if user.user_ref == row.challenger_ref else row.challenger_ref
        await cls._send_notification(
            user_ref=recipient,
            notif_type="challenge_status",
            idempotency_key=f"challenge:{updated.id}:{updated.status}",
            payload={
                "message": _STATUS_MESSAGES.get(updated.status, "El reto sobre «{topic}» cambió de estado.").format(
                    topic=_short_topic(updated.topic)
                ),
                "challenge_id": updated.id,
                "actor_handle": pseudonymize_ref(user.user_ref),
                "status": updated.status,
                "topic": updated.topic,
            },
        )
        return updated

    @staticmethod
    def _resolve_winner(scores_map: dict[str, float]) -> tuple[str | None, bool]:
        if len(scores_map) < 2:
            return None, False
        ranked = sorted(scores_map.items(), key=lambda item: item[1], reverse=True)
        if ranked[0][1] == ranked[1][1]:
            return None, True
        return ranked[0][0], False

    @classmethod
    async def submit_duel_score(
        cls,
        db: Session,
        user: AuthUser,
        challenge_id: str,
        payload: ChallengeScoreSubmitIn,
    ) -> ChallengeDuelScoreOut:
        row = ChallengeRepository.get_by_id(db, challenge_id, for_update=True)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reto no encontrado")
        if user.user_ref not in (row.challenger_ref, row.challenged_ref):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para este reto")
        if row.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El duelo ya fue completado y no admite nuevos puntajes",
            )
        if row.status != "accepted":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El reto debe estar aceptado")

        if ChallengeRepository.get_duel_score(db, challenge_id, user.user_ref):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya registraste tu puntaje para este duelo",
            )

        correct = min(payload.correct_answers, payload.total_questions)
        accuracy = round((correct / payload.total_questions) * 100.0, 2)
        handle = pseudonymize_ref(user.user_ref)

        try:
            ChallengeRepository.create_duel_score(
                db,
                challenge_id=challenge_id,
                user_ref=user.user_ref,
                pseudonym_handle=handle,
                correct_answers=correct,
                total_questions=payload.total_questions,
                accuracy=accuracy,
            )
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya registraste tu puntaje para este duelo",
            ) from exc

        score_rows = ChallengeRepository.list_duel_scores(db, challenge_id)
        scores_map = {item.pseudonym_handle: item.accuracy for item in score_rows}
        winner_handle, is_tie = cls._resolve_winner(scores_map)

        if len(score_rows) >= 2 and row.status == "accepted":
            row = ChallengeRepository.update_status(db, row, "completed")
            recipient = row.challenged_ref if user.user_ref == row.challenger_ref else row.challenger_ref
            await asyncio.gather(
                cls._send_notification(
                    user_ref=recipient,
                    notif_type="challenge_status",
                    idempotency_key=f"challenge:{row.id}:completed",
                    payload={
                        "message": _duel_result_message(
                            _short_topic(row.topic),
                            is_tie=is_tie,
                            recipient_won=winner_handle == pseudonymize_ref(recipient),
                        ),
                        "challenge_id": row.id,
                        "actor_handle": handle,
                        "status": "completed",
                        "topic": row.topic,
                        "is_tie": is_tie,
                        "winner_handle": winner_handle,
                    },
                ),
                cls._award_duel_points(
                    challenge_id=row.id,
                    score_rows=score_rows,
                    winner_handle=winner_handle,
                    is_tie=is_tie,
                ),
            )

        return ChallengeDuelScoreOut(
            challenge_id=row.id,
            status=row.status,
            scores=scores_map,
            winner_handle=winner_handle,
            is_tie=is_tie,
        )

    @classmethod
    def erase_user_data(cls, db: Session, user_ref: str) -> dict:
        pseudonym = pseudonymize_ref(user_ref)
        challenges_updated, duel_scores_updated = ChallengeRepository.erase_user_data(
            db, user_ref=user_ref, pseudonym_ref=pseudonym
        )
        return {
            "user_ref_redacted": True,
            "challenges_updated": challenges_updated,
            "duel_scores_updated": duel_scores_updated,
        }

    @classmethod
    async def hidden_league_handles(cls) -> frozenset[str]:
        """Handles de quienes eligieron no aparecer (preferencia en gamification-service).

        Caché de 60 s. Si gamificación no responde se usa la última lista conocida; sin ninguna, no
        se excluye a nadie y se registra una advertencia (la liga solo muestra handles seudonimizados).
        """
        now = time.monotonic()
        cached = cls._hidden_handles_cache
        if cached and cached[0] > now:
            return cached[1]
        settings = get_settings()
        svc_token, api_key = await cls._internal_auth(settings)
        res = await cls._http_client.get_json(
            gamification_url(settings.GAMIFICATION_URL, "hidden_handles"),
            token=svc_token,
            api_key=api_key,
            default={},
        )
        if res.ok and isinstance(res.data, dict):
            handles = frozenset(res.data.get("handles") or [])
            cls._hidden_handles_cache = (now + cls.HIDDEN_HANDLES_TTL_SECONDS, handles)
            return handles
        if cached:
            logger.warning("Liga semanal: gamificación no respondió; se usa la última lista de ocultos")
            return cached[1]
        logger.warning("Liga semanal: sin lista de ocultos (gamificación no respondió); no se excluye a nadie")
        return frozenset()

    @classmethod
    def get_weekly_league(
        cls,
        db: Session,
        *,
        limit: int = 20,
        viewer_ref: str | None = None,
        hidden_handles: frozenset[str] = frozenset(),
    ) -> list[WeeklyLeagueEntryOut]:
        """Liga de los últimos 7 días: ranking de competición (empates comparten posición) por
        puntaje de liga y victorias; dentro de un empate, handle ascendente para un orden estable.
        Quienes pidieron no aparecer se excluyen antes de numerar (no dejan huecos)."""
        since = datetime.now(timezone.utc) - timedelta(days=7)
        rows = ChallengeRepository.list_weekly_duel_scores(db, since=since)

        by_challenge: dict[str, dict[str, float]] = {}
        for row in rows:
            by_challenge.setdefault(row.challenge_id, {})[row.pseudonym_handle] = row.accuracy

        totals: dict[str, dict[str, int]] = {}
        for scores in by_challenge.values():
            winner, is_tie = cls._resolve_winner(scores)
            for handle, accuracy in scores.items():
                entry = totals.setdefault(handle, {"wins": 0, "points": 0})
                entry["points"] += int(round(accuracy))
                if not is_tie and winner == handle:
                    entry["wins"] += 1

        ordered = sorted(
            ((handle, stats) for handle, stats in totals.items() if handle not in hidden_handles),
            key=lambda item: (-item[1]["points"], -item[1]["wins"], item[0]),
        )
        viewer_handle = pseudonymize_ref(viewer_ref) if viewer_ref else None
        entries: list[WeeklyLeagueEntryOut] = []
        previous: tuple[int, int] | None = None
        rank = 0
        for idx, (handle, stats) in enumerate(ordered[:limit], start=1):
            key = (stats["points"], stats["wins"])
            if key != previous:
                rank, previous = idx, key
            entries.append(
                WeeklyLeagueEntryOut(
                    rank=rank,
                    handle=handle,
                    wins=stats["wins"],
                    points=stats["points"],
                    is_me=handle == viewer_handle,
                )
            )
        return entries
