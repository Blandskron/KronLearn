"""Esquemas del servicio: los contratos de entrada y salida viven en kronlearn-shared."""

from kronlearn_shared.contracts import (
    NotificationOutContract as NotificationOut,
    NotificationSendContract as NotificationIn,
    NotificationsMarkAllReadContract as NotificationsMarkAllRead,
    NotificationsPageContract as NotificationsPage,
    NotificationTypeLiteral as NotificationType,
    NotificationUnreadCountContract as NotificationUnreadCount,
)

__all__ = [
    "NotificationIn",
    "NotificationOut",
    "NotificationType",
    "NotificationUnreadCount",
    "NotificationsMarkAllRead",
    "NotificationsPage",
]
