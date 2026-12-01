from sqlalchemy.orm import Session
from app.schemas.notification import (
    NotificationIn,
    NotificationsQuery,
    NotificationsPage,
    NotificationOut,
    AnimalArchetypeOut,
)
from app.repositories.notification_repository import NotificationRepository


class NotificationService:
    def __init__(self, db: Session):
        self.repo = NotificationRepository(db)

    # -----------------------------------------------------
    # Crear notificación
    # -----------------------------------------------------
    def send(self, data: NotificationIn) -> NotificationOut:
        n = self.repo.create(data)
        return NotificationOut.model_validate(n)

    # -----------------------------------------------------
    # Listar notificaciones
    # -----------------------------------------------------
    def list_me(self, user_ref: str, q: NotificationsQuery) -> NotificationsPage:
        items, total = self.repo.list_for_user(user_ref, q)
        return NotificationsPage(
            items=[NotificationOut.model_validate(i) for i in items],
            total=total,
            limit=q.limit,
            offset=q.offset
        )

    # -----------------------------------------------------
    # Últimas 30 notificaciones
    # -----------------------------------------------------
    def latest_notifications(self, user_ref: str, limit: int = 30) -> NotificationsPage:
        items, total = self.repo.latest(user_ref, limit)
        return NotificationsPage(
            items=[NotificationOut.model_validate(i) for i in items],
            total=total,
            limit=limit,
            offset=0
        )

    # -----------------------------------------------------
    # Últimas 20 no leídas
    # -----------------------------------------------------
    def latest_unread(self, user_ref: str, limit: int = 20) -> NotificationsPage:
        items, total = self.repo.latest_unread(user_ref, limit)
        return NotificationsPage(
            items=[NotificationOut.model_validate(i) for i in items],
            total=total,
            limit=limit,
            offset=0
        )

    # -----------------------------------------------------
    # Marcar como leída(s)
    # -----------------------------------------------------
    def mark_read(self, user_ref: str, notification_id: int) -> bool:
        return self.repo.mark_as_read(user_ref, notification_id)

    def mark_all_read(self, user_ref: str) -> int:
        return self.repo.mark_all_as_read(user_ref)

    # -----------------------------------------------------
    # Limpieza de notificaciones leídas antiguas
    # -----------------------------------------------------
    def cleanup_old_read(self, user_ref: str, days: int = 30) -> int:
        return self.repo.delete_old_read(user_ref, days)

    # -----------------------------------------------------
    # Animal aleatorio (sin repetir)
    # -----------------------------------------------------
    def random_animal(self, user_ref: str) -> AnimalArchetypeOut:
        animal = self.repo.random_animal(user_ref)
        if not animal:
            return None
        return AnimalArchetypeOut.model_validate(animal, from_attributes=True)

