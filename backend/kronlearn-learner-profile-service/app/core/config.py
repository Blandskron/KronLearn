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


@lru_cache
def get_settings() -> Settings:
    return Settings()
