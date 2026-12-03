"""Lógica de negocio desacoplada para Retos Universales."""

import asyncio
import logging
import os

import httpx
from fastapi import HTTPException, status
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security import AuthUser
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.challenge_repository import ChallengeRepository
from app.schemas.challenge import AvailableChallengesOut, ChallengeSendIn

logger = logging.getLogger(__name__)


class ChallengeService:
    @staticmethod
    def _auth_headers(token: str | None = None, api_key: str | None = None) -> dict[str, str]:
        return InternalServiceClient.build_headers(token=token, api_key=api_key)

    @staticmethod
    def _internal_api_key(settings) -> str:
        internal_keys = [k.strip() for k in os.getenv("INTERNAL_API_KEYS", "").split(",") if k.strip()]
        if internal_keys:
            return internal_keys[0]
        return (getattr(settings, "IA_CHALLENGES_TOKEN", "") or "").strip()

    @classmethod
    async def get_available(cls, user: AuthUser) -> AvailableChallengesOut:
        settings = get_settings()
        token = user.raw_token or ""
        profile_data: dict = {}
        courses_data: list[dict] = []

        async def _fetch_profile():
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    r = await client.get(
                        f"{settings.PROFILE_URL}/api/v1/profile/me",
                        headers=cls._auth_headers(token=token),
                    )
                    if r.status_code == 200:
                        return r.json()
            except Exception as exc:
                logger.warning("No se pudo consultar PROFILE: %s", exc)
            return {}

        async def _fetch_courses():
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    r = await client.get(
                        f"{settings.LEVELS_URL}/api/v1/levels/me",
                        headers=cls._auth_headers(token=token),
                    )
                    if r.status_code == 200:
                        return r.json()
            except Exception as exc:
                logger.warning("No se pudo consultar LEVELS: %s", exc)
            return []

        profile_data, courses_data = await asyncio.gather(_fetch_profile(), _fetch_courses())
        topic = profile_data.get("target_topic") or "Aprendizaje General"
        return AvailableChallengesOut(topic=topic, courses=courses_data if isinstance(courses_data, list) else [])

    @classmethod
    async def send_challenge(cls, db: Session, user: AuthUser, data: ChallengeSendIn):
        if data.challenged_ref == user.user_ref:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes retarte a ti mismo")

        challenge = ChallengeRepository.create(db, user.user_ref, data)
        settings = get_settings()

        api_key = cls._internal_api_key(settings)
        if api_key:
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    await client.post(
                        f"{settings.NOTIFICATIONS_URL}/api/v1/notifications/send",
                        json={
                            "user_ref": data.challenged_ref,
                            "type": "challenge_received",
                            "payload": {
                                "challenge_id": challenge.id,
                                "from_user": user.user_ref,
                                "topic": data.topic,
                                "message": data.message or "",
                            },
                        },
                        headers=cls._auth_headers(api_key=api_key),
                    )
            except Exception as exc:
                logger.warning("No se pudo enviar notificación de reto: %s", exc)

        return challenge

    @staticmethod
    def update_status(db: Session, user: AuthUser, challenge_id: str, new_status: str):
        row = ChallengeRepository.get_by_id(db, challenge_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reto no encontrado")
        if user.user_ref not in (row.challenger_ref, row.challenged_ref):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para modificar este reto")

        allowed_transitions = {
            "sent": {"accepted", "rejected"},
            "accepted": {"completed"},
            "rejected": set(),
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
        return ChallengeRepository.update_status(db, row, new_status)
