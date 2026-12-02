from sqlalchemy.orm import Session
from sqlalchemy import select, func, update, delete
from typing import Sequence, Tuple
from datetime import datetime, timedelta, timezone

from app.models.notification import Notification
from app.models.animal import AnimalArchetype, UserAnimalHistory
from app.schemas.notification import NotificationIn, NotificationsQuery


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    # -----------------------------------------------------
    # Crear notificación
    # -----------------------------------------------------
    def create(self, data: NotificationIn) -> Notification:
        n = Notification(
            user_ref=data.user_ref,
            type=data.type,
            payload=data.payload,
            is_read=False,
        )
        self.db.add(n)
        self.db.flush()
        return n

    # -----------------------------------------------------
    # Listar notificaciones para el usuario
    # -----------------------------------------------------
    def list_for_user(self, user_ref: str, q: NotificationsQuery) -> Tuple[Sequence[Notification], int]:
        stmt = select(Notification).where(Notification.user_ref == user_ref)
        if q.only_unread:
            stmt = stmt.where(Notification.is_read.is_(False))
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery()))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(q.limit).offset(q.offset)
        items = self.db.scalars(stmt).all()
        return items, int(total or 0)

    # -----------------------------------------------------
    # Últimas 30 notificaciones
    # -----------------------------------------------------
    def latest(self, user_ref: str, limit: int = 30) -> Tuple[Sequence[Notification], int]:
        stmt = (
            select(Notification)
            .where(Notification.user_ref == user_ref)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        items = self.db.scalars(stmt).all()
        return items, len(items)

    # -----------------------------------------------------
    # Últimas 20 no leídas
    # -----------------------------------------------------
    def latest_unread(self, user_ref: str, limit: int = 20) -> Tuple[Sequence[Notification], int]:
        stmt = (
            select(Notification)
            .where(Notification.user_ref == user_ref, Notification.is_read.is_(False))
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        items = self.db.scalars(stmt).all()
        return items, len(items)

    # -----------------------------------------------------
    # Marcar como leída(s)
    # -----------------------------------------------------
    def mark_as_read(self, user_ref: str, notification_id: int) -> bool:
        stmt = (
            update(Notification)
            .where(Notification.id == notification_id, Notification.user_ref == user_ref)
            .values(is_read=True)
            .execution_options(synchronize_session="fetch")
        )
        result = self.db.execute(stmt)
        return result.rowcount > 0

    def mark_all_as_read(self, user_ref: str) -> int:
        stmt = (
            update(Notification)
            .where(Notification.user_ref == user_ref, Notification.is_read.is_(False))
            .values(is_read=True)
            .execution_options(synchronize_session="fetch")
        )
        result = self.db.execute(stmt)
        return result.rowcount or 0

    # -----------------------------------------------------
    # Eliminar notificaciones leídas antiguas
    # -----------------------------------------------------
    def delete_old_read(self, user_ref: str, days: int = 30) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = (
            delete(Notification)
            .where(
                Notification.user_ref == user_ref,
                Notification.is_read.is_(True),
                Notification.created_at < cutoff,
            )
        )
        result = self.db.execute(stmt)
        return result.rowcount or 0

    # -----------------------------------------------------
    # 🐾 Animal aleatorio (sin repetir)
    # -----------------------------------------------------
    def random_animal(self, user_ref: str):
        # Último animal asignado
        last = self.db.scalar(
            select(UserAnimalHistory.animal_id)
            .where(UserAnimalHistory.user_ref == user_ref)
            .order_by(UserAnimalHistory.assigned_at.desc())
            .limit(1)
        )

        # Seleccionamos uno distinto al último
        stmt = select(AnimalArchetype)
        if last:
            stmt = stmt.where(AnimalArchetype.id != last)
        stmt = stmt.order_by(func.random()).limit(1)

        result = self.db.scalars(stmt).first()
        return result
