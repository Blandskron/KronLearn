from datetime import date

from kronlearn_shared.contracts import LeaderboardEntryContract
from pydantic import BaseModel, Field, field_validator

# Ranking público: contrato compartido (handle seudonimizado, nunca user_ref).
RankingEntryOut = LeaderboardEntryContract


class AdminPointsAdjustmentIn(BaseModel):
    """Ajuste administrativo: destinatario y motivo obligatorios; el límite se valida contra la configuración."""

    target_user_ref: str = Field(..., min_length=1, max_length=128)
    points: int = Field(..., description="Cantidad de puntos (+/-), distinta de 0")
    reason: str = Field(..., min_length=3, max_length=255)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)

    @field_validator("points")
    @classmethod
    def _non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("points debe ser distinto de 0")
        return value


class RankingAdminEntryOut(BaseModel):
    """Entrada del ranking administrativo: incluye el identificador interno para soporte y moderación."""

    rank: int = Field(..., ge=1)
    user_ref: str
    handle: str
    total_points: int


class StreakSettingsIn(BaseModel):
    """Preferencias de racha que el usuario sí controla: su zona horaria IANA (por ejemplo America/Santiago)."""

    timezone: str = Field(..., min_length=1, max_length=64)


class StreakCheckinIn(BaseModel):
    """Obsoleto: se mantiene para clientes 1.x. Los minutos y el protector ya no se declaran desde el cliente;
    la racha se deriva de eventos de estudio y los protectores se aplican solos. Solo ``timezone`` tiene efecto."""

    minutes_studied: int | None = Field(default=None, ge=1, le=600)
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=240)
    use_freeze: bool | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)


class StreakStatusOut(BaseModel):
    user_ref: str
    current_streak: int = Field(..., ge=0, description="Racha vigente hoy (0 si ya se rompió)")
    longest_streak: int = Field(..., ge=0)
    freeze_available: int = Field(..., ge=0)
    timezone: str
    last_study_date: date | None = None
    studied_today: bool
    at_risk: bool = Field(..., description="La racha sigue viva pero hoy aún no hay estudio registrado")
    active_dates: list[str] = Field(default_factory=list, description="Últimos 30 días con estudio (ISO)")
