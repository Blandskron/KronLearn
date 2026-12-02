from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de kronlearn-learner-profile-service."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Profile-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./profile.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    INTERNAL_API_KEYS: str = ""

    LLM_PROVIDER: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_FALLBACK_CHAIN: str = "groq,ollama,deterministic"
    LLM_TEMPERATURE: float = 0.5
    LLM_MAX_TOKENS: int = 1000


@lru_cache
def get_settings() -> Settings:
    return Settings()
