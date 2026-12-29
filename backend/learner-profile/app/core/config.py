from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de kronlearn-learner-profile-service."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Profile-Service"
    API_V1_PREFIX: str = "/api/v1"
    # `APP_ENV` como en el resto del ecosistema; `ENV` se acepta una versión por compatibilidad.
    APP_ENV: str = Field(default="dev", validation_alias=AliasChoices("APP_ENV", "ENV"))

    DATABASE_URL: str = "sqlite:///./profile.db"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_SERVICE_CLIENT_ID: str = ""
    KRONIAM_SERVICE_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    INTERNAL_API_KEYS: str = ""
    # Solo se validan aquí; FieldEncryptor y pseudonymize_ref los leen del entorno.
    PII_ENCRYPTION_KEY: str = ""
    PII_PSEUDONYM_SALT: str = ""

    # Servicios que pueden consultar consentimientos y quién puede reintentar supresiones.
    CONSENT_STATUS_ALLOWED_SERVICES: str = "coaching,curriculum,evaluation,activities,challenges,levels,gamification"
    ERASURE_RETRY_ALLOWED_SERVICES: str = "ops,profile"

    # Edad mínima para crear un perfil sin intervención de un adulto (Ley 21.719: 14 años).
    MIN_AGE: int = Field(default=14, ge=5, le=18)

    # Aviso de privacidad: el responsable y su contacto dependen del despliegue.
    PRIVACY_CONTROLLER_NAME: str = "KronLearn"
    PRIVACY_CONTACT_EMAIL: str = ""

    # Límites por usuario (ventana deslizante en memoria, por réplica). 0 desactiva.
    RATE_LIMIT_PROFILE_INIT_PER_HOUR: int = Field(default=5, ge=0, le=1000)
    RATE_LIMIT_PROFILE_WRITES_PER_MINUTE: int = Field(default=30, ge=0, le=10_000)
    RATE_LIMIT_EXPORT_PER_HOUR: int = Field(default=3, ge=0, le=1000)

    # Si se define, GET /metrics exige `Authorization: Bearer <token>`.
    METRICS_TOKEN: str = ""

    # Servicios de dominio a los que se propagan exportación y supresión (DSAR / ARCO).
    GAMIFICATION_URL: str = "http://gamification:8002"
    CURRICULUM_URL: str = "http://curriculum:8007"
    EVALUATION_URL: str = "http://evaluation:8006"
    CHALLENGES_URL: str = "http://challenges:8030"
    CERTIFICATES_URL: str = "http://certificates:8008"
    COACHING_URL: str = "http://coaching:8020"
    ACTIVITIES_URL: str = "http://activities:8004"
    LEARNING_PATHS_URL: str = "http://levels:8003"
    NOTIFICATIONS_URL: str = "http://notifications:8005"
    PRIVACY_HTTP_TIMEOUT_SECONDS: float = 10.0

    LLM_PROVIDER: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_FALLBACK_CHAIN: str = "groq,ollama,deterministic"
    LLM_TEMPERATURE: float = 0.5
    LLM_MAX_TOKENS: int = 1000

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in {"prod", "production"}

    @staticmethod
    def _split(value: str) -> frozenset[str]:
        return frozenset(v.strip() for v in value.split(",") if v.strip())

    @property
    def consent_status_services(self) -> frozenset[str]:
        return self._split(self.CONSENT_STATUS_ALLOWED_SERVICES)

    @property
    def erasure_retry_services(self) -> frozenset[str]:
        return self._split(self.ERASURE_RETRY_ALLOWED_SERVICES)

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
        if not self.is_production:
            return self
        missing = [
            name for name in ("PII_ENCRYPTION_KEY", "PII_PSEUDONYM_SALT") if not getattr(self, name).strip()
        ]
        if not self.INTERNAL_API_KEYS.strip() and not self.has_kroniam_service_auth:
            missing.insert(0, "INTERNAL_API_KEYS (o KRONIAM_SERVICE_CLIENT_ID/SECRET)")
        if missing:
            raise ValueError(f"En producción faltan variables obligatorias: {', '.join(missing)}")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
