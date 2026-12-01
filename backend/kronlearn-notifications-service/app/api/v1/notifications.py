from fastapi import APIRouter, Depends, Query, status, Path
from sqlalchemy.orm import Session
from typing import Optional

from app.core.security.auth import get_current_user, TokenUser
from app.core.security.ia_keys import verify_service_api_key
from app.schemas.notification import (
    NotificationIn,
    NotificationOut,
    NotificationsQuery,
    NotificationsPage,
)
from app.services.notification_service import NotificationService
from app.utils.common import get_db

router = APIRouter(prefix="/notifications", tags=["notifications"])


# -----------------------------------------------------------
# 📤 Enviar notificación (usado por COACHING/EVALUATION/CURRICULUM)
# -----------------------------------------------------------
@router.post(
    "/send",
    response_model=NotificationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar notificación in-app",
    description="Acepta **X-API-KEY** (COACHING/EVALUATION/CURRICULUM). Registra notificación in-app.",
)
def send_notification(
    payload: NotificationIn,
    db: Session = Depends(get_db),
    _service_key: Optional[str] = Depends(lambda x_api_key=Depends(verify_service_api_key): x_api_key),
):
    service = NotificationService(db)
    out = service.send(payload)
    db.commit()
    return out


# -----------------------------------------------------------
# 📥 Listar notificaciones (solo no leídas por defecto)
# -----------------------------------------------------------
@router.get(
    "/me",
    response_model=NotificationsPage,
    summary="Listar mis notificaciones",
    description="Requiere JWT. Por defecto solo muestra no leídas.",
)
def get_my_notifications(
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    only_unread: bool = Query(True),
):
    q = NotificationsQuery(limit=limit, offset=offset, only_unread=only_unread)
    service = NotificationService(db)
    return service.list_me(user_ref=user.user_ref, q=q)


# -----------------------------------------------------------
# 🕓 Últimas 30 notificaciones (limpia las leídas antiguas)
# -----------------------------------------------------------
@router.get(
    "/me/latest",
    response_model=NotificationsPage,
    summary="Obtener las últimas 30 notificaciones",
    description="Incluye leídas y no leídas, elimina las más antiguas automáticamente.",
)
def get_latest_notifications(
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = NotificationService(db)
    service.cleanup_old_read(user_ref=user.user_ref)
    db.commit()
    return service.latest_notifications(user_ref=user.user_ref, limit=30)


# -----------------------------------------------------------
# 🔔 Últimas 20 no leídas
# -----------------------------------------------------------
@router.get(
    "/me/unread",
    response_model=NotificationsPage,
    summary="Obtener las últimas 20 no leídas",
)
def get_unread_notifications(
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = NotificationService(db)
    return service.latest_unread(user_ref=user.user_ref, limit=20)


# -----------------------------------------------------------
# ✅ Marcar una como leída
# -----------------------------------------------------------
@router.patch(
    "/{id}/read",
    status_code=status.HTTP_200_OK,
    summary="Marcar notificación como leída",
)
def mark_notification_read(
    id: int = Path(..., description="ID de la notificación"),
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = NotificationService(db)
    ok = service.mark_read(user.user_ref, id)
    if not ok:
        return {"success": False, "message": "No encontrada o no pertenece al usuario"}
    db.commit()
    return {"success": True, "message": f"Notificación {id} marcada como leída"}


# -----------------------------------------------------------
# ✅ Marcar todas como leídas
# -----------------------------------------------------------
@router.post(
    "/mark-all-read",
    status_code=status.HTTP_200_OK,
    summary="Marcar todas las notificaciones como leídas",
)
def mark_all_notifications_read(
    user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = NotificationService(db)
    count = service.mark_all_read(user.user_ref)
    db.commit()
    return {"success": True, "updated": count}
