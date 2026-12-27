"""Rutas de avisos in-app. Registro canónico en ``kronlearn_shared.contracts.NOTIFICATIONS_ENDPOINTS``."""

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security.auth import TokenUser, get_current_user
from app.core.security.ia_keys import verify_service_api_key
from app.schemas.notification import (
    NotificationIn,
    NotificationOut,
    NotificationsMarkAllRead,
    NotificationsPage,
    NotificationUnreadCount,
)
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.post(
    "/send",
    response_model=NotificationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar notificación in-app (servicios internos)",
    description=(
        "Requiere **X-API-KEY** de `INTERNAL_API_KEYS`. El cuerpo sigue `NotificationSendContract`. "
        "`201` al crear; `200` con el aviso existente si se repite la `idempotency_key` del mismo emisor "
        "y destinatario; `403` si el emisor no puede enviar ese tipo."
    ),
)
def send_notification(
    payload: NotificationIn,
    response: Response,
    db: Session = Depends(get_db),
    issuer: str = Depends(verify_service_api_key),
):
    notification, created = NotificationService(db).send(payload, issuer=issuer)
    if not created:
        response.status_code = status.HTTP_200_OK
    return notification


@router.get("/me", response_model=NotificationsPage, summary="Listar mis notificaciones")
def get_my_notifications(
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    only_unread: bool = Query(False, description="Solo no leídas; por defecto todas, las más recientes primero"),
):
    return NotificationService(db).list_me(user.user_ref, limit=limit, offset=offset, only_unread=only_unread)


@router.get("/me/unread-count", response_model=NotificationUnreadCount, summary="Cantidad de no leídas")
def get_my_unread_count(user: TokenUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return NotificationService(db).unread_count(user.user_ref)


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationOut,
    summary="Marcar notificación como leída",
    description="Idempotente. `404` si no existe o pertenece a otra persona.",
)
def mark_notification_read(
    notification_id: int = Path(..., ge=1, description="ID de la notificación"),
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return NotificationService(db).mark_read(user.user_ref, notification_id)


@router.post("/mark-all-read", response_model=NotificationsMarkAllRead, summary="Marcar todas como leídas")
def mark_all_notifications_read(user: TokenUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return NotificationService(db).mark_all_read(user.user_ref)
