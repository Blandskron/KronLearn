"""Lógica de negocio desacoplada para Retos Universales y Duelos 1v1."""

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import os

from fastapi import HTTPException, status
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security import AuthUser, pseudonymize_ref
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


class ChallengeService:
    _http_client: InternalServiceClient = InternalServiceClient(timeout_seconds=6.0)

    @classmethod
    async def aclose_http_client(cls) -> None:
        await cls._http_client.aclose()

    @staticmethod
    def _internal_api_key(settings) -> str:
        raw_internal = (getattr(settings, "INTERNAL_API_KEYS", "") or os.getenv("INTERNAL_API_KEYS", "")).strip()
        internal_keys = [k.strip() for k in raw_internal.split(",") if k.strip()]
        if internal_keys:
            return internal_keys[0]
        return (getattr(settings, "IA_CHALLENGES_TOKEN", "") or "").strip()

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
        api_key = cls._internal_api_key(settings)
        if not api_key:
            logger.warning("XP de duelo omitida: sin INTERNAL_API_KEYS ni IA_CHALLENGES_TOKEN")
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
            res = await cls._http_client.post_json(
                f"{settings.GAMIFICATION_URL}/api/v1/gamification/points/add-internal",
                payload={
                    "user_ref": item.user_ref,
                    "points": points,
                    "reason": reason,
                    "idempotency_key": f"challenge-duel:{challenge_id}:{item.user_ref}",
                },
                api_key=api_key,
                default={},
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
    ) -> None:
        settings = get_settings()
        api_key = cls._internal_api_key(settings)
        if not api_key:
            logger.warning("Notificación '%s' omitida: sin INTERNAL_API_KEYS ni IA_CHALLENGES_TOKEN", notif_type)
            return
        res = await cls._http_client.post_json(
            f"{settings.NOTIFICATIONS_URL}/api/v1/notifications/send",
            payload={
                "user_ref": user_ref,
                "type": notif_type,
                "payload": payload,
            },
            api_key=api_key,
            default={},
        )
        if not res.ok:
            logger.warning(
                "Error enviando notificación '%s' (status=%s, error=%s)",
                notif_type,
                res.status_code,
                res.error,
            )

    @classmethod
    async def get_available(cls, user: AuthUser) -> AvailableChallengesOut:
        settings = get_settings()
        token = user.raw_token or ""

        profile_res, courses_res = await asyncio.gather(
            cls._http_client.get_json(
                f"{settings.PROFILE_URL}/api/v1/profile/me",
                token=token,
                default={},
            ),
            cls._http_client.get_json(
                f"{settings.LEVELS_URL}/api/v1/levels/me",
                token=token,
                default=[],
            ),
        )
        profile_data = profile_res.data if isinstance(profile_res.data, dict) else {}
        courses_data = courses_res.data if isinstance(courses_res.data, list) else []
        topic = profile_data.get("target_topic") or "Aprendizaje General"
        return AvailableChallengesOut(topic=topic, courses=courses_data)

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
            payload={
                "challenge_id": challenge.id,
                "from_user": user.user_ref,
                "topic": challenge.topic,
                "message": challenge.message or "",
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
            payload={
                "challenge_id": updated.id,
                "actor_ref": user.user_ref,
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
                    payload={
                        "challenge_id": row.id,
                        "actor_ref": user.user_ref,
                        "status": "completed",
                        "topic": row.topic,
                        "is_tie": is_tie,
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
    def get_weekly_league(cls, db: Session, *, limit: int = 20) -> list[WeeklyLeagueEntryOut]:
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

        ordered = sorted(totals.items(), key=lambda item: (item[1]["points"], item[1]["wins"]), reverse=True)[:limit]
        return [
            WeeklyLeagueEntryOut(rank=idx, handle=handle, wins=stats["wins"], points=stats["points"])
            for idx, (handle, stats) in enumerate(ordered, start=1)
        ]
