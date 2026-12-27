from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de kronlearn-learning-paths-service (cursos, niveles, evaluación y certificación)."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Levels-Service"
    API_V1_PREFIX: str = "/api/v1"
    # `APP_ENV` como en el resto del ecosistema; `ENV` se acepta una versión por compatibilidad.
    APP_ENV: str = Field(default="dev", validation_alias=AliasChoices("APP_ENV", "ENV"))

    DATABASE_URL: str = "sqlite:///./levels.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    # Identidades `servicio:secreto`. La propia (`levels:`) firma las llamadas salientes.
    INTERNAL_API_KEYS: str = ""
    # Servicios que pueden aprobar niveles por revisión pedagógica y reintentar sincronizaciones.
    LEVEL_APPROVAL_ALLOWED_SERVICES: str = "curriculum"
    SYNC_RETRY_ALLOWED_SERVICES: str = "ops"
    # Quién puede pedir que se regeneren las preguntas de respaldo (identidad de INTERNAL_API_KEYS).
    QUESTION_REGEN_ALLOWED_SERVICES: str = "ops"
    # Si se define, GET /metrics exige `Authorization: Bearer <token>`.
    METRICS_TOKEN: str = ""

    GAMIFICATION_URL: str = "http://gamification:8002"
    CERTIFICATES_URL: str = "http://certificates:8008"
    NOTIFICATIONS_URL: str = "http://notifications:8005"
    EVALUATION_URL: str = "http://evaluation:8006"
    ACTIVITIES_URL: str = "http://activities:8004"
    # De aquí se obtiene el blueprint al materializar (nunca del navegador).
    CURRICULUM_URL: str = "http://curriculum:8007"

    POINTS_PER_LEVEL: int = 50
    POINTS_COURSE_BONUS: int = 200

    # Integridad de evaluación (auditoría, Ciclo 0)
    LEVEL_ATTEMPTS_PER_HOUR: int = 3
    CERTIFICATE_MIN_AVERAGE: float = 70.0
    AUTHORING_ROLES: str = "admin,instructor"

    # Banco de preguntas (Ciclo 3): evaluation escribe las preguntas de cada nivel al materializar.
    # Lo que no llegue a tiempo se completa con plantillas y queda marcado (D4).
    QUESTION_GENERATION_ENABLED: bool = True
    QUESTION_GENERATION_CONCURRENCY: int = 4
    QUESTION_GENERATION_TIMEOUT_SECONDS: float = 25.0
    QUESTION_GENERATION_BUDGET_SECONDS: float = 50.0

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in {"prod", "production"}

    @property
    def authoring_roles(self) -> set[str]:
        return {r.strip().lower() for r in self.AUTHORING_ROLES.split(",") if r.strip()}

    @property
    def level_approval_services(self) -> set[str]:
        return {s.strip().lower() for s in self.LEVEL_APPROVAL_ALLOWED_SERVICES.split(",") if s.strip()}

    @property
    def question_regen_services(self) -> set[str]:
        return {s.strip().lower() for s in self.QUESTION_REGEN_ALLOWED_SERVICES.split(",") if s.strip()}

    @property
    def sync_retry_services(self) -> set[str]:
        return {s.strip().lower() for s in self.SYNC_RETRY_ALLOWED_SERVICES.split(",") if s.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
