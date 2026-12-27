"""Contratos compartidos de notificaciones in-app entre microservicios y frontend.

Fuente única de los tipos de aviso, del formato de envío y de las rutas de notifications-service. Los
emisores (gamification, challenges) construyen ``NotificationSendContract`` y lo envían con
``kronlearn_shared.http.send_notification``; nadie copia la lista de tipos ni arma la URL a mano.

Desde 1.1.0 el envío es idempotente por (emisor, destinatario, ``idempotency_key``): repetirlo devuelve
el aviso existente, así que los emisores pueden reintentar. Cada emisor solo envía sus tipos
(``NOTIFICATION_TYPES_BY_ISSUER``).

2.0.0 deja solo los tipos con emisor real y agrega la revisión de certificados del catálogo. Criterio: se
avisa de lo que ocurre sin que la persona esté presente o lo provoca otra persona (un reto, una decisión del
instructor, una racha perdida); lo que la persona acaba de hacer ya lo ve en pantalla. Los avisos guardados
con tipos retirados se siguen leyendo (``NotificationOutContract.type`` es abierto).

Privacidad: el payload lo ve el destinatario y sale en su exportación ARCO, así que nunca lleva el
``user_ref`` de otra persona. Para nombrar a un tercero se usa su handle seudonimizado
(``pseudonymize_ref``). ``sanitize_notification_payload`` retira esas claves de los avisos antiguos.
"""

import json
from datetime import datetime
from typing import Any, Literal

from pydantic import ConfigDict, Field, model_validator

from kronlearn_shared.contracts.base import KronLearnBaseModel

NOTIFICATIONS_CONTRACT_VERSION = "2.0.0"
MAX_NOTIFICATION_MESSAGE_LENGTH = 280
MAX_NOTIFICATION_PAYLOAD_BYTES = 4096

NotificationTypeLiteral = Literal[
    # challenges: otra persona te reta o responde tu reto.
    "challenge_received",
    "challenge_status",
    # gamification: rango alcanzado tras un otorgamiento de otro servicio; racha perdida.
    "badge_awarded",
    "streak_lost",
    # learning-paths: el instructor tiene una revisión pendiente; el estudiante recibe la decisión.
    "certificate_review_requested",
    "certificate_review_decided",
]

# Tipos de versiones anteriores sin emisor. Pueden seguir en la tabla y se leen con una etiqueta genérica.
RETIRED_NOTIFICATION_TYPES: frozenset[str] = frozenset(
    {
        "coaching_feedback",
        "challenge_sent",
        "level_approved",
        "points_awarded",
        "system",
        "module_completed",
        "course_designed",
        "evaluation_ready",
        "route_adapted",
    }
)

NOTIFICATION_TYPES: frozenset[str] = frozenset(NotificationTypeLiteral.__args__)

# Tipos que puede enviar cada emisor identificado por su entrada ``servicio:secreto`` de INTERNAL_API_KEYS.
# Un emisor identificado que no figura aquí no envía avisos. Las entradas sin prefijo (``unknown``) siguen
# aceptadas para cualquier tipo por compatibilidad: identifique a cada emisor para que la regla aplique.
NOTIFICATION_TYPES_BY_ISSUER: dict[str, frozenset[str]] = {
    "gamification": frozenset({"badge_awarded", "streak_lost"}),
    "challenges": frozenset({"challenge_received", "challenge_status"}),
    "levels": frozenset({"certificate_review_requested", "certificate_review_decided"}),
}

# Claves que identifican a una persona con su user_ref interno. Prohibidas en payloads nuevos y
# retiradas de los antiguos al leerlos o exportarlos.
THIRD_PARTY_REF_KEYS: frozenset[str] = frozenset(
    {"user_ref", "from_user", "actor_ref", "challenger_ref", "challenged_ref", "reviewer_ref", "student_ref"}
)


def sanitize_notification_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Copia del payload sin claves con ``user_ref`` de terceros (avisos guardados antes de 1.0.0)."""
    return {k: v for k, v in (payload or {}).items() if k not in THIRD_PARTY_REF_KEYS}


class NotificationPayloadContract(KronLearnBaseModel):
    """Contenido de un aviso: ``message`` es el texto visible; el resto son datos del tipo.

    Admite campos adicionales (``challenge_id``, ``badge_code``, ...) dentro de un tamaño acotado,
    pero nunca claves con el ``user_ref`` de otra persona.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, extra="allow")

    message: str = Field(..., min_length=1, max_length=MAX_NOTIFICATION_MESSAGE_LENGTH)

    @model_validator(mode="after")
    def _bounded_and_without_refs(self) -> "NotificationPayloadContract":
        forbidden = sorted(set(self.model_extra or {}) & THIRD_PARTY_REF_KEYS)
        if forbidden:
            raise ValueError(f"El payload no puede incluir user_ref de terceros: {forbidden}")
        size = len(json.dumps(self.model_dump(mode="json"), ensure_ascii=False).encode("utf-8"))
        if size > MAX_NOTIFICATION_PAYLOAD_BYTES:
            raise ValueError(f"El payload ocupa {size} bytes; el máximo es {MAX_NOTIFICATION_PAYLOAD_BYTES}")
        return self


class NotificationSendContract(KronLearnBaseModel):
    """Aviso que un servicio interno envía a ``POST /api/v1/notifications/send`` (X-API-KEY)."""

    schema_version: str = NOTIFICATIONS_CONTRACT_VERSION
    user_ref: str = Field(..., min_length=1, max_length=128, description="Destinatario del aviso")
    type: NotificationTypeLiteral
    payload: NotificationPayloadContract
    idempotency_key: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        description="Única por emisor y destinatario; con ella un reintento no duplica el aviso",
    )


class NotificationOutContract(KronLearnBaseModel):
    """Aviso tal como lo ve su destinatario.

    ``type`` y ``payload`` son abiertos para que los avisos guardados con versiones anteriores sigan
    leyéndose; el servicio entrega el payload ya saneado.
    """

    id: int
    user_ref: str
    type: str
    payload: dict[str, Any]
    is_read: bool
    created_at: datetime
    read_at: datetime | None = None


class NotificationsPageContract(KronLearnBaseModel):
    """Página de avisos del usuario; ``unread_count`` es el total de no leídos, no solo los de la página."""

    items: list[NotificationOutContract]
    total: int
    limit: int
    offset: int
    unread_count: int = 0


class NotificationUnreadCountContract(KronLearnBaseModel):
    """Respuesta de ``GET /me/unread-count``: consulta liviana para el indicador de la campana."""

    unread_count: int


class NotificationsMarkAllReadContract(KronLearnBaseModel):
    """Respuesta de ``POST /mark-all-read``: avisos que pasaron a leídos."""

    updated: int


NOTIFICATIONS_ENDPOINTS: dict[str, tuple[str, str]] = {
    "send": ("POST", "/api/v1/notifications/send"),
    "me": ("GET", "/api/v1/notifications/me"),
    "unread_count": ("GET", "/api/v1/notifications/me/unread-count"),
    "mark_read": ("PATCH", "/api/v1/notifications/{notification_id}/read"),
    "mark_all_read": ("POST", "/api/v1/notifications/mark-all-read"),
    "privacy_export": ("GET", "/api/v1/notifications/internal/privacy/export/{user_ref}"),
    "privacy_erasure": ("DELETE", "/api/v1/notifications/internal/privacy/erasure/{user_ref}"),
}


def notifications_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = NOTIFICATIONS_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
