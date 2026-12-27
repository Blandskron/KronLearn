from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del servicio unificado de Actividades y Glosario."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Activities-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./activities.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    INTERNAL_API_KEYS: str = ""
    IA_ACTIVITIES_TOKEN: str = ""

    PROFILE_URL: str = "http://profile:8001"
    GAMIFICATION_URL: str = "http://gamification:8002"
    LEVELS_URL: str = "http://levels:8003"
    CERTIFICATES_URL: str = "http://certificates:8008"

    HTTP_TIMEOUT_SECONDS: float = 8.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
