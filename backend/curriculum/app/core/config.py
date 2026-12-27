from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de kronlearn-curriculum-service."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Curriculum-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./curriculum.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    LLM_PROVIDER: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_FALLBACK_CHAIN: str = "groq,ollama,deterministic"
    LLM_TEMPERATURE: float = 0.4
    LLM_MAX_TOKENS: int = 2000

    LEVELS_URL: str = "http://levels:8003"
    # El perfil y los consentimientos se leen de learner-profile (no se aceptan del cliente).
    PROFILE_URL: str = "http://profile:8001"
    INTERNAL_API_KEYS: str = ""
    IA_CURRICULUM_TOKEN: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
