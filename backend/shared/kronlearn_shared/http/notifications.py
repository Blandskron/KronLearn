"""Envío de avisos in-app a notifications-service desde cualquier servicio emisor."""

import logging
from typing import Any

from kronlearn_shared.contracts.notifications import NotificationSendContract, notifications_url
from kronlearn_shared.http.client import InternalServiceClient, ServiceResult

logger = logging.getLogger(__name__)

NOTIFICATION_RETRIES = 2


async def send_notification(
    client: InternalServiceClient,
    base_url: str,
    notification: NotificationSendContract,
    *,
    api_key: str | None = None,
    token: str | None = None,
) -> ServiceResult[dict[str, Any]]:
    """Envía un aviso validado por el contrato. Nunca lanza: devuelve ``ServiceResult``.

    Acepta cuenta de servicio KronIAM (``token``) y/o clave interna heredada (``api_key``).
    Con ``idempotency_key`` reintenta errores transitorios (el receptor devuelve el aviso existente si
    el envío se repite); sin ella no reintenta, porque un reintento podría duplicar el aviso. Un fallo
    queda en el log con el tipo de aviso (nunca el ``user_ref``) y no debe revertir la operación de
    negocio que lo originó.
    """
    result = await client.post_json(
        notifications_url(base_url, "send"),
        notification.model_dump(mode="json"),
        token=token,
        api_key=api_key,
        default={},
        retries=NOTIFICATION_RETRIES if notification.idempotency_key else 0,
    )
    if not result.ok:
        logger.warning(
            "Aviso '%s' no entregado (status=%s, error=%s)", notification.type, result.status_code, result.error
        )
    return result
