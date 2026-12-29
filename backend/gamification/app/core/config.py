from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROD_ENVS = {"prod", "production"}


class Settings(BaseSettings):
    # Project
    PROJECT_NAME: str = "KronLearn-Core-Gamification-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = Field(default="dev", validation_alias=AliasChoices("APP_ENV", "ENV"))

    # Database
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str = "gamification_kronlearn_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: str = "5432"

    # KronIAM (RFC 7662) & Seguridad
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_SERVICE_CLIENT_ID: str = ""
    KRONIAM_SERVICE_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    INTERNAL_API_KEYS: str = ""
    # Debe coincidir con el de challenges-service para que los handles seudonimizados sean consistentes.
    PII_PSEUDONYM_SALT: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    # Servicios vecinos
    NOTIFICATIONS_URL: str = "http://notifications:8005"
    HTTP_TIMEOUT_SECONDS: float = Field(default=5.0, gt=0, le=60)

    # Reglas de negocio
    ADMIN_ADJUSTMENT_LIMIT: int = Field(default=5000, ge=1, le=1_000_000)
    # Abuso: XP positivos que un mismo servicio emisor puede otorgar a un usuario por día UTC (0 = sin tope).
    # 2000 cubre un día intenso legítimo (~20 niveles a 50 XP + 2 cursos a 200 XP) con margen.
    POINTS_DAILY_CAP_PER_ISSUER: int = Field(default=2000, ge=0, le=1_000_000)
    # Límite de peticiones por usuario y minuto en endpoints de estudiante (por réplica).
    RATE_LIMIT_READS_PER_MINUTE: int = Field(default=120, ge=0, le=10_000)
    RATE_LIMIT_WRITES_PER_MINUTE: int = Field(default=20, ge=0, le=10_000)
    # Segundos que una réplica reutiliza una página del ranking público (0 desactiva la caché).
    RANKING_CACHE_SECONDS: int = Field(default=30, ge=0, le=300)
    # Si se define, GET /metrics exige `Authorization: Bearer <token>` (bearer_token de Prometheus).
    METRICS_TOKEN: str = ""
    # Puntos entre un rango y el siguiente (Explorador 0, Practicante 1×, Especialista 2×, ...).
    POINTS_PER_TIER: int = Field(default=5000, ge=1, le=1_000_000)
    # Zona horaria de las rachas hasta que el usuario envíe la suya (X-Timezone o /streak/settings).
    STREAK_DEFAULT_TIMEZONE: str = "UTC"
    # Protectores de racha: cubren días sin estudio; se gana uno cada N días seguidos, hasta un máximo.
    STREAK_FREEZE_MAX: int = Field(default=2, ge=0, le=30)
    STREAK_FREEZE_EVERY_DAYS: int = Field(default=7, ge=1, le=365)
    # Racha mínima perdida que genera notificación (evita avisos por rachas de 1 o 2 días).
    STREAK_LOSS_NOTIFY_MIN: int = Field(default=3, ge=1, le=365)

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore", populate_by_name=True)

    @property
    def is_production(self) -> bool:
        return self.ENV.strip().lower() in _PROD_ENVS

    @property
    def internal_api_keys(self) -> list[str]:
        return [k.strip() for k in self.INTERNAL_API_KEYS.split(",") if k.strip()]

    @field_validator("STREAK_DEFAULT_TIMEZONE")
    @classmethod
    def _valid_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"STREAK_DEFAULT_TIMEZONE no es una zona IANA válida: {value!r}") from exc
        return value

    @property
    def has_kroniam_service_auth(self) -> bool:
        return bool(
            self.KRONIAM_SERVER_URL.strip()
            and self.KRONIAM_API_CLIENT_ID.strip()
            and self.KRONIAM_API_CLIENT_SECRET.strip()
            and self.KRONIAM_SERVICE_CLIENT_ID.strip()
            and self.KRONIAM_SERVICE_CLIENT_SECRET.strip()
        )

    @model_validator(mode="after")
    def _require_secrets_in_production(self) -> "Settings":
        """Falla al arrancar en producción si faltan secretos sin los cuales el servicio opera degradado en silencio."""
        if not self.is_production:
            return self
        missing = []
        if not self.internal_api_keys and not self.has_kroniam_service_auth:
            missing.append("INTERNAL_API_KEYS (o KRONIAM_SERVICE_CLIENT_ID/SECRET)")
        if not self.PII_PSEUDONYM_SALT.strip():
            missing.append("PII_PSEUDONYM_SALT")
        if missing:
            raise ValueError(f"Variables obligatorias en producción sin configurar: {', '.join(missing)}")
        return self


@lru_cache
def get_settings() -> Settings:
    """Singleton de configuración."""
    return Settings()
