"""Notificaciones de gamificación hacia notifications-service.

Se envían después del commit (BackgroundTasks de FastAPI): un fallo de notificación nunca revierte
puntos, insignias ni rachas. Cada aviso lleva una ``idempotency_key`` estable, así que los errores
transitorios se reintentan sin duplicarlo (notifications-service devuelve el aviso existente).
"""

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from kronlearn_shared.contracts import NotificationSendContract
from kronlearn_shared.http import InternalServiceClient, send_notification
from kronlearn_shared.security import aresolve_internal_auth
from pydantic import ValidationError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

SERVICE_NAME = "gamification"


@dataclass(frozen=True)
class PendingNotification:
    user_ref: str
    type: str
    payload: dict[str, Any] = field(default_factory=dict)
    idempotency_key: str | None = None

    def to_contract(self) -> NotificationSendContract:
        return NotificationSendContract(
            user_ref=self.user_ref, type=self.type, payload=self.payload, idempotency_key=self.idempotency_key
        )


def badge_awarded(user_ref: str, *, badge_code: str, tier_level: int, tier_name: str) -> PendingNotification:
    return PendingNotification(
        user_ref=user_ref,
        type="badge_awarded",
        idempotency_key=f"badge:{badge_code}",
        payload={
            "message": f"¡Alcanzaste el rango {tier_name}!",
            "badge_code": badge_code,
            "tier_level": tier_level,
            "tier_name": tier_name,
        },
    )


def streak_lost(user_ref: str, *, previous_streak: int, lost_on: date) -> PendingNotification:
    """``lost_on``: día de estudio que reinició la racha (una pérdida por día como máximo)."""
    return PendingNotification(
        user_ref=user_ref,
        type="streak_lost",
        idempotency_key=f"streak-lost:{lost_on.isoformat()}",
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
        svc_token, api_key = await aresolve_internal_auth(settings.internal_api_keys, SERVICE_NAME)
        if not svc_token and not api_key:
            logger.warning("Notificaciones omitidas (%d): sin credenciales internas configuradas", len(notifications))
            return
        for item in notifications:
            # send_notification reintenta errores transitorios: la idempotency_key evita duplicados.
            try:
                contract = item.to_contract()
            except ValidationError as exc:
                logger.error("Notificación %s fuera de contrato, no enviada: %s", item.type, exc.errors(include_input=False))
                continue
            await send_notification(
                cls._client(), settings.NOTIFICATIONS_URL, contract, token=svc_token, api_key=api_key
            )
