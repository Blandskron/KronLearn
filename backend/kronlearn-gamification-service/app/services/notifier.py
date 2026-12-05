"""Notificaciones de gamificación hacia notifications-service.

Se envían después del commit (BackgroundTasks de FastAPI): un fallo de notificación nunca revierte
puntos, insignias ni rachas. Cada fallo queda en el log con el tipo y el usuario.
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security import resolve_internal_api_key

from app.core.config import get_settings

logger = logging.getLogger(__name__)

SERVICE_NAME = "gamification"


@dataclass(frozen=True)
class PendingNotification:
    user_ref: str
    type: str
    payload: dict[str, Any] = field(default_factory=dict)


def badge_awarded(user_ref: str, *, badge_code: str, tier_level: int, tier_name: str) -> PendingNotification:
    return PendingNotification(
        user_ref=user_ref,
        type="badge_awarded",
        payload={
            "message": f"¡Alcanzaste el rango {tier_name}!",
            "badge_code": badge_code,
            "tier_level": tier_level,
            "tier_name": tier_name,
        },
    )


def streak_lost(user_ref: str, *, previous_streak: int) -> PendingNotification:
    return PendingNotification(
        user_ref=user_ref,
        type="streak_lost",
        payload={
            "message": f"Tu racha de {previous_streak} días terminó. Hoy empezaste una nueva.",
            "previous_streak": previous_streak,
        },
    )


class Notifier:
    _http: InternalServiceClient | None = None

    @classmethod
    def _client(cls) -> InternalServiceClient:
        if cls._http is None:
            cls._http = InternalServiceClient(timeout_seconds=get_settings().HTTP_TIMEOUT_SECONDS)
        return cls._http

    @classmethod
    async def aclose(cls) -> None:
        if cls._http is not None:
            await cls._http.aclose()
            cls._http = None

    @classmethod
    async def send_all(cls, notifications: list[PendingNotification]) -> None:
        settings = get_settings()
        api_key = resolve_internal_api_key(settings.internal_api_keys, SERVICE_NAME)
        if not api_key:
            logger.warning("Notificaciones omitidas (%d): sin INTERNAL_API_KEYS configurada", len(notifications))
            return
        url = f"{settings.NOTIFICATIONS_URL}/api/v1/notifications/send"
        for item in notifications:
            # Sin reintentos: notifications-service no es idempotente y un reintento podría duplicar el aviso.
            result = await cls._client().post_json(
                url,
                {"user_ref": item.user_ref, "type": item.type, "payload": item.payload},
                api_key=api_key,
                default={},
            )
            if not result.ok:
                logger.warning(
                    "Notificación %s no entregada (user_ref=%s): %s", item.type, item.user_ref, result.error
                )
