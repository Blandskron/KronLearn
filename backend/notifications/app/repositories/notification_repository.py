"""Acceso a ``notifications``. Solo hace flush: el servicio decide el commit."""

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.schemas.notification import NotificationIn


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: NotificationIn, *, issuer: str) -> Notification:
        n = Notification(
            user_ref=data.user_ref,
            type=data.type,
            payload=data.payload.model_dump(mode="json"),
            is_read=False,
            issuer=issuer,
            idempotency_key=data.idempotency_key,
        )
        self.db.add(n)
        self.db.flush()
        return n

    def find_by_idempotency_key(self, *, issuer: str, user_ref: str, idempotency_key: str) -> Notification | None:
        return self.db.scalar(
            select(Notification).where(
                Notification.issuer == issuer,
                Notification.user_ref == user_ref,
                Notification.idempotency_key == idempotency_key,
            )
        )

    def list_for_user(
        self, user_ref: str, *, limit: int, offset: int, only_unread: bool
    ) -> tuple[Sequence[Notification], int]:
        filters = [Notification.user_ref == user_ref]
        if only_unread:
            filters.append(Notification.is_read.is_(False))
        total = self.db.scalar(select(func.count()).select_from(Notification).where(*filters))
        items = self.db.scalars(
            select(Notification)
            .where(*filters)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return items, int(total or 0)

    def count_unread(self, user_ref: str) -> int:
        stmt = (
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_ref == user_ref, Notification.is_read.is_(False))
        )
        return int(self.db.scalar(stmt) or 0)

    def get_owned(self, user_ref: str, notification_id: int) -> Notification | None:
        return self.db.scalar(
            select(Notification).where(Notification.id == notification_id, Notification.user_ref == user_ref)
        )

    def mark_as_read(self, notification: Notification, *, now: datetime) -> bool:
        """Marca un aviso; devuelve False si ya estaba leído (conserva el primer ``read_at``)."""
        if notification.is_read:
            return False
        notification.is_read = True
        notification.read_at = now
        self.db.flush()
        return True

    def mark_all_as_read(self, user_ref: str) -> int:
        result = self.db.execute(
            update(Notification)
            .where(Notification.user_ref == user_ref, Notification.is_read.is_(False))
            .values(is_read=True, read_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session=False)
        )
        return result.rowcount or 0
