from pydantic import BaseModel, ConfigDict, Field
from typing import Any, Optional, Literal
from datetime import datetime

NotificationType = Literal[
    "coaching_feedback",
    "challenge_received",
    "challenge_sent",
    "challenge_status",
    "level_approved",
    "points_awarded",
    "system",
    "module_completed",
    "course_designed",
    "evaluation_ready",
    "route_adapted",
    "badge_awarded",
    "streak_lost",
]


class NotificationIn(BaseModel):
    user_ref: str = Field(..., description="Destinatario de la notificación")
    type: NotificationType = "system"
    payload: dict[str, Any]


class NotificationOut(BaseModel):
    id: int
    user_ref: str
    type: str
    payload: dict[str, Any]
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationsQuery(BaseModel):
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)
    only_unread: bool = False


class NotificationsPage(BaseModel):
    items: list[NotificationOut]
    total: int
    limit: int
    offset: int


# ---------------------------------------------------------
# 🐾 Nuevo esquema: Arquetipo animal
# ---------------------------------------------------------
class AnimalArchetypeOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    strengths: Optional[dict]
    weaknesses: Optional[dict]
