"""Contratos compartidos de gamificación entre microservicios y frontend.

Fuente única del formato de otorgamiento de puntos, resultado, historial, ranking, saldo con rango,
insignias y eventos de estudio. Los servicios emisores (learning-paths, challenges) envían
``PointsAwardContract`` a ``POST /api/v1/gamification/points/add-internal``; los que registran estudio
sin otorgar puntos (activities) envían ``StudyEventContract`` a ``POST /api/v1/gamification/streak/events``.
Gamificación es la única fuente de rangos, insignias y rachas: ningún otro servicio debe calcularlos.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import Field, field_validator

from kronlearn_shared.contracts.base import KronLearnBaseModel

POINTS_CONTRACT_VERSION = "1.0.0"
PROGRESS_CONTRACT_VERSION = "1.0.0"
MAX_INTERNAL_POINTS_PER_AWARD = 10_000

PointsSourceLiteral = Literal[
    "level_passed",
    "course_completed",
    "duel_result",
    "activity_completed",
    "admin_adjustment",
    "migration",
    "other",
]

StudySourceLiteral = Literal["level_passed", "course_completed", "duel_result", "activity_completed"]

# Orígenes que cuentan como día de estudio para la racha (los ajustes y migraciones no cuentan).
STUDY_SOURCES: frozenset[str] = frozenset(StudySourceLiteral.__args__)


class PointsAwardContract(KronLearnBaseModel):
    """Otorgamiento (o descuento) de puntos emitido por un servicio interno.

    ``idempotency_key`` es opcional en 1.x por compatibilidad, pero todo emisor debe enviarla:
    sin ella un reintento puede otorgar dos veces. El servicio receptor la acota por emisor y usuario.
    """

    schema_version: str = POINTS_CONTRACT_VERSION
    user_ref: str = Field(..., min_length=1, max_length=128)
    points: int = Field(..., ge=-MAX_INTERNAL_POINTS_PER_AWARD, le=MAX_INTERNAL_POINTS_PER_AWARD)
    reason: str = Field(default="", max_length=255)
    source: PointsSourceLiteral = "other"
    source_ref: str | None = Field(default=None, max_length=128)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)

    @field_validator("points")
    @classmethod
    def _non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("points debe ser distinto de 0")
        return value


class PointsAwardResultContract(KronLearnBaseModel):
    """Resultado de un otorgamiento: delta pedido frente a delta aplicado (el saldo nunca baja de 0)."""

    schema_version: str = POINTS_CONTRACT_VERSION
    user_ref: str
    requested_delta: int
    applied_delta: int
    total_points: int
    duplicate: bool = False
    transaction_id: str | None = None
    delta_points: int = Field(
        ..., description="Obsoleto: igual a applied_delta. Se mantiene por compatibilidad con clientes 1.x."
    )


class PointsTransactionContract(KronLearnBaseModel):
    """Movimiento del historial visible para el propio usuario (sin datos del emisor ni del actor)."""

    id: str
    delta: int
    balance_after: int
    source: str
    source_ref: str | None = None
    reason: str = ""
    created_at: datetime


class PointsHistoryContract(KronLearnBaseModel):
    """Página del historial de movimientos, del más reciente al más antiguo."""

    items: list[PointsTransactionContract] = Field(default_factory=list)
    next_offset: int | None = None


class LeaderboardEntryContract(KronLearnBaseModel):
    """Entrada pública del ranking: identificador seudonimizado, nunca el user_ref interno."""

    rank: int = Field(..., ge=1)
    handle: str
    total_points: int
    is_me: bool = False
    hidden: bool = Field(
        default=False,
        description="Solo en la posición propia: el usuario eligió no aparecer para los demás (desde 0.5.0)",
    )


class TierContract(KronLearnBaseModel):
    """Rango del catálogo de gamificación. ``min_points`` es el saldo desde el que se alcanza."""

    level: int = Field(..., ge=1)
    code: str
    name: str
    min_points: int = Field(..., ge=0)


class PointsBalanceContract(KronLearnBaseModel):
    """Saldo del usuario con su rango actual y el avance hacia el siguiente.

    Compatible hacia atrás con la respuesta 1.x de ``GET /points/me`` (``user_ref`` y ``total_points``).
    ``next_tier`` y ``points_to_next_tier`` son ``None`` en el rango máximo.
    """

    schema_version: str = PROGRESS_CONTRACT_VERSION
    user_ref: str
    total_points: int = Field(..., ge=0)
    tier: TierContract
    next_tier: TierContract | None = None
    points_to_next_tier: int | None = Field(default=None, ge=0)
    tier_progress: float = Field(..., ge=0.0, le=1.0, description="Avance dentro del rango actual (0 a 1)")


class BadgeContract(KronLearnBaseModel):
    """Insignia del catálogo con su estado para el usuario. ``awarded_at`` es ``None`` si no la tiene."""

    code: str
    kind: Literal["tier"] = "tier"
    title: str
    level: int = Field(..., ge=1)
    required_points: int = Field(..., ge=0)
    unlocked: bool
    awarded_at: datetime | None = None


class BadgesContract(KronLearnBaseModel):
    """Catálogo completo de insignias con el estado del usuario y su saldo actual."""

    schema_version: str = PROGRESS_CONTRACT_VERSION
    user_ref: str
    total_points: int = Field(..., ge=0)
    items: list[BadgeContract] = Field(default_factory=list)


class StudyEventContract(KronLearnBaseModel):
    """Evidencia de estudio emitida por un servicio interno; alimenta la racha sin otorgar puntos.

    ``occurred_at`` debe ser el instante del hecho (no el del envío) para que un reintento cuente el
    mismo día local. Si se omite, el receptor usa su hora actual. Registrar el mismo día dos veces es
    idempotente.
    """

    schema_version: str = PROGRESS_CONTRACT_VERSION
    user_ref: str = Field(..., min_length=1, max_length=128)
    source: StudySourceLiteral
    source_ref: str | None = Field(default=None, max_length=128)
    occurred_at: datetime | None = None

    @field_validator("occurred_at")
    @classmethod
    def _aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("occurred_at debe incluir zona horaria (por ejemplo, terminar en Z)")
        return value


class StudyEventResultContract(KronLearnBaseModel):
    """Resultado de registrar estudio: día local contado y racha resultante."""

    schema_version: str = PROGRESS_CONTRACT_VERSION
    user_ref: str
    study_date: date
    new_day: bool
    current_streak: int = Field(..., ge=0)
    longest_streak: int = Field(..., ge=0)


PRIVACY_CONTRACT_VERSION = "1.0.0"


class GamificationPreferencesContract(KronLearnBaseModel):
    """Preferencias del usuario sobre su visibilidad en gamificación."""

    show_in_leaderboard: bool = Field(
        default=True, description="Si es False, no aparece en el ranking global ni en la liga semanal"
    )


class GamificationExportContract(KronLearnBaseModel):
    """Exportación DSAR (portabilidad) de todos los datos de gamificación de un usuario.

    No incluye datos de terceros: el historial omite ``actor_ref`` (identificador del administrador).
    """

    schema_version: str = PRIVACY_CONTRACT_VERSION
    user_ref: str
    exported_at: datetime
    total_points: int
    preferences: GamificationPreferencesContract
    transactions: list[dict] = Field(default_factory=list)
    badges: list[dict] = Field(default_factory=list)
    streak: dict | None = None
    study_days: list[date] = Field(default_factory=list)
    award_rejections: list[dict] = Field(default_factory=list)


class GamificationErasureResultContract(KronLearnBaseModel):
    """Resultado de la supresión (derecho al olvido) en gamificación. Idempotente."""

    schema_version: str = PRIVACY_CONTRACT_VERSION
    user_ref: str
    deleted: dict[str, int] = Field(default_factory=dict)
    actor_refs_redacted: int = Field(
        default=0, description="Movimientos de otros usuarios donde figuraba como administrador (se anonimiza)"
    )


class HiddenLeaderboardHandlesContract(KronLearnBaseModel):
    """Handles seudonimizados de quienes pidieron no aparecer (uso interno de challenges-service)."""

    handles: list[str] = Field(default_factory=list)


# --- Rutas del proveedor ---------------------------------------------------------------------------
# Fuente única de las rutas de gamification que usan otros servicios. Los consumidores construyen sus
# URL con ``gamification_url`` y la suite de gamification verifica que expone cada una con su método:
# renombrar una ruta sin actualizar este registro (y con ello a los consumidores) rompe CI.
GAMIFICATION_ENDPOINTS: dict[str, tuple[str, str]] = {
    "award": ("POST", "/api/v1/gamification/points/add-internal"),
    "balance_me": ("GET", "/api/v1/gamification/points/me"),
    "badges_me": ("GET", "/api/v1/gamification/badges/me"),
    "study_event": ("POST", "/api/v1/gamification/streak/events"),
    "ranking": ("GET", "/api/v1/gamification/ranking"),
    "ranking_me": ("GET", "/api/v1/gamification/ranking/me"),
    "preferences_me": ("GET", "/api/v1/gamification/preferences/me"),
    "hidden_handles": ("GET", "/api/v1/gamification/internal/leaderboard/hidden-handles"),
    "privacy_export": ("GET", "/api/v1/gamification/internal/users/{user_ref}/export"),
    "privacy_erase": ("DELETE", "/api/v1/gamification/internal/users/{user_ref}"),
}


def gamification_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = GAMIFICATION_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
