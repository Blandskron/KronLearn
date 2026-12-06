"""Reglas de negocio de los avisos. El servicio es dueño de la transacción (commit o rollback)."""

import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status
from kronlearn_shared.contracts import NOTIFICATION_TYPES_BY_ISSUER, sanitize_notification_payload
from kronlearn_shared.security import UNKNOWN_SERVICE
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.metrics import MARKED_READ, SENT
from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import (
    NotificationIn,
    NotificationOut,
    NotificationsMarkAllRead,
    NotificationsPage,
    NotificationUnreadCount,
)

logger = logging.getLogger(__name__)


def to_out(n: Notification) -> NotificationOut:
    """Aviso para su destinatario, sin user_ref de terceros aunque se haya guardado con una versión anterior."""
    return NotificationOut(
        id=n.id,
        user_ref=n.user_ref,
        type=n.type,
        payload=sanitize_notification_payload(n.payload),
        is_read=n.is_read,
        created_at=n.created_at,
        read_at=n.read_at,
    )


def issuer_may_send(issuer: str, notif_type: str) -> bool:
    """Un emisor identificado solo envía sus tipos; una clave sin prefijo (``unknown``) envía cualquiera."""
    if issuer == UNKNOWN_SERVICE:
        return True
    return notif_type in NOTIFICATION_TYPES_BY_ISSUER.get(issuer, frozenset())


class NotificationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = NotificationRepository(db)

    def send(self, data: NotificationIn, *, issuer: str) -> tuple[NotificationOut, bool]:
        """Registra el aviso. Devuelve ``(aviso, creado)``: ``creado`` es False si la clave ya se usó."""
        if not issuer_may_send(issuer, data.type):
            SENT.inc(issuer=issuer, type=data.type, outcome="forbidden")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"El servicio '{issuer}' no puede enviar avisos de tipo '{data.type}'",
            )
        if data.idempotency_key:
            existing = self._existing(data, issuer)
            if existing is not None:
                SENT.inc(issuer=issuer, type=data.type, outcome="duplicate")
                return to_out(existing), False
        try:
            created = self.repo.create(data, issuer=issuer)
            self.db.commit()
        except IntegrityError:
            # Otro envío con la misma clave ganó la carrera: se devuelve el suyo.
            self.db.rollback()
            existing = self._existing(data, issuer) if data.idempotency_key else None
            if existing is None:
                raise
            SENT.inc(issuer=issuer, type=data.type, outcome="duplicate")
            return to_out(existing), False
        SENT.inc(issuer=issuer, type=data.type, outcome="created")
        return to_out(created), True

    def _existing(self, data: NotificationIn, issuer: str) -> Notification | None:
        return self.repo.find_by_idempotency_key(
            issuer=issuer, user_ref=data.user_ref, idempotency_key=data.idempotency_key or ""
        )

    def list_me(self, user_ref: str, *, limit: int, offset: int, only_unread: bool) -> NotificationsPage:
        items, total = self.repo.list_for_user(user_ref, limit=limit, offset=offset, only_unread=only_unread)
        return NotificationsPage(
            items=[to_out(i) for i in items],
            total=total,
            limit=limit,
            offset=offset,
            unread_count=self.repo.count_unread(user_ref),
        )

    def unread_count(self, user_ref: str) -> NotificationUnreadCount:
        return NotificationUnreadCount(unread_count=self.repo.count_unread(user_ref))

    def mark_read(self, user_ref: str, notification_id: int) -> NotificationOut:
        """Idempotente: marcar dos veces conserva el primer ``read_at``. 404 si no existe o es de otra persona."""
        notification = self.repo.get_owned(user_ref, notification_id)
        if notification is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificación no encontrada")
        if self.repo.mark_as_read(notification, now=datetime.now(timezone.utc)):
            self.db.commit()
            MARKED_READ.inc(mode="one")
        return to_out(notification)

    def mark_all_read(self, user_ref: str) -> NotificationsMarkAllRead:
        updated = self.repo.mark_all_as_read(user_ref)
        self.db.commit()
        if updated:
            MARKED_READ.inc(updated, mode="all")
        return NotificationsMarkAllRead(updated=updated)
