"""Avisos de learning-paths hacia notifications-service (revisión de certificados del catálogo).

Se envían después del commit y, desde una ruta, después de responder (``BackgroundTasks``): ni un fallo ni
la latencia de notifications afectan la corrección ni la decisión del instructor. Cada aviso lleva una
``idempotency_key`` estable por revisión y estado, así que ``send_notification`` reintenta sin duplicarlo.
Criterio de la auditoría (Ciclo 4): se avisa de lo que decide otra persona; el estudiante que completa un
curso ya ve el resultado en pantalla, por eso esa emisión no genera aviso.

Privacidad: el aviso al instructor no lleva el nombre ni el ``user_ref`` del estudiante; lo ve en la lista
de revisiones, que exige su rol.
"""

import logging
from datetime import datetime
from typing import Any

from fastapi import BackgroundTasks
from kronlearn_shared.contracts import NotificationSendContract
from kronlearn_shared.http import send_notification
from pydantic import ValidationError

from app.core.config import get_settings
from app.models.level import CertificateReview
from app.services.common import http_client, internal_auth

logger = logging.getLogger(__name__)

_TITLE_MAX = 120
_NOTE_MAX = 160


def _short(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _stamp(moment: datetime | None) -> str:
    return moment.isoformat() if moment else "sin-fecha"


def review_requested(review: CertificateReview, *, owner_ref: str, course_title: str) -> dict[str, Any]:
    """Para el autor del curso: hay un certificado esperando su revisión (también si se reabre tras un rechazo)."""
    title = _short(course_title, _TITLE_MAX)
    return {
        "user_ref": owner_ref,
        "type": "certificate_review_requested",
        "idempotency_key": f"review:{review.id}:requested:{_stamp(review.requested_at)}",
        "payload": {
            "message": f"Tienes un certificado por revisar en «{title}».",
            "review_id": review.id,
            "catalog_course_id": review.catalog_course_id,
            "course_title": course_title[:255],
        },
    }


def review_decided(review: CertificateReview, *, course_title: str) -> dict[str, Any]:
    """Para el estudiante: el instructor aprobó (certificado emitido) o pidió mejoras, con su comentario."""
    title = _short(course_title, _TITLE_MAX)
    if review.status == "approved":
        message = f"Tu certificado de «{title}» fue aprobado."
    else:
        message = f"El instructor pidió mejoras en «{title}»: {_short(review.note, _NOTE_MAX)}"
    payload: dict[str, Any] = {
        "message": message,
        "review_id": review.id,
        "course_id": review.course_id,
        "course_title": course_title[:255],
        "status": review.status,
    }
    if review.status == "approved" and review.certificate_code:
        payload["certificate_code"] = review.certificate_code
    return {
        "user_ref": review.user_ref,
        "type": "certificate_review_decided",
        "idempotency_key": f"review:{review.id}:{review.status}:{_stamp(review.decided_at)}",
        "payload": payload,
    }


async def notify(notification: dict[str, Any]) -> None:
    """Valida contra el contrato y envía. Nunca lanza: un aviso perdido no deshace la revisión."""
    settings = get_settings()
    svc_token, api_key = await internal_auth(settings)
    if not svc_token and not api_key:
        logger.warning("Aviso '%s' omitido: sin credenciales internas", notification.get("type"))
        return
    try:
        contract = NotificationSendContract.model_validate(notification)
    except ValidationError as exc:
        logger.error("Aviso '%s' fuera de contrato, no enviado: %s", notification.get("type"), exc.errors(include_input=False))
        return
    await send_notification(http_client, settings.NOTIFICATIONS_URL, contract, token=svc_token, api_key=api_key)


async def deliver(notification: dict[str, Any], background: BackgroundTasks | None) -> None:
    """Con ``background`` el aviso sale después de la respuesta; sin él (scripts, pruebas), se envía ya."""
    if background is None:
        await notify(notification)
    else:
        background.add_task(notify, notification)
