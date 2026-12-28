"""Derechos ARCO de notifications: avisos recibidos por un usuario."""

from kronlearn_shared.contracts import sanitize_notification_payload
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.notification import Notification


class NotificationsPrivacyRepository:
    @staticmethod
    def export_user_data(db: Session, user_ref: str) -> dict:
        """Avisos del usuario sin identidades de terceros (los payloads antiguos se sanean al exportar)."""
        rows = db.scalars(
            select(Notification).where(Notification.user_ref == user_ref).order_by(Notification.created_at, Notification.id)
        ).all()
        return {
            "notifications": [
                {
                    "type": n.type,
                    "payload": sanitize_notification_payload(n.payload),
                    "is_read": n.is_read,
                    "created_at": n.created_at.isoformat(),
                    "read_at": n.read_at.isoformat() if n.read_at else None,
                }
                for n in rows
            ]
        }

    @staticmethod
    def erase_user_data(db: Session, user_ref: str) -> dict[str, int]:
        """Borra sin hacer commit (lo hace el router compartido)."""
        return {"notifications": db.execute(delete(Notification).where(Notification.user_ref == user_ref)).rowcount}
