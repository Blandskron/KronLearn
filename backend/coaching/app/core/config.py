from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del servicio kronlearn-coaching-service."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Coaching-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./coaching.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    # Claves `servicio:secreto` aceptadas en los endpoints internos (exportación/supresión ARCO).
    INTERNAL_API_KEYS: str = ""
    # Consentimientos (afectivo e IA externa) que se verifican en learner-profile.
    PROFILE_URL: str = "http://profile:8001"

    LLM_PROVIDER: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_FALLBACK_CHAIN: str = "groq,ollama,deterministic"
    LLM_TEMPERATURE: float = 0.6
    LLM_MAX_TOKENS: int = 400


@lru_cache
def get_settings() -> Settings:
    return Settings()
