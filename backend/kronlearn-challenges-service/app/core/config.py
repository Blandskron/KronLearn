from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de KRONLEARN-CHALLENGES-SERVICE."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Challenges-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./challenges.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    NOTIFICATIONS_URL: str = "http://notifications:8005"
    PROFILE_URL: str = "http://profile:8001"
    LEVELS_URL: str = "http://levels:8003"
    GAMIFICATION_URL: str = "http://gamification:8002"

    INTERNAL_API_KEYS: str = ""
    IA_CHALLENGES_TOKEN: str = ""
    PII_PSEUDONYM_SALT: str = ""

    CHALLENGE_SEND_RATE_LIMIT: int = 20
    CHALLENGE_SEND_RATE_WINDOW_SECONDS: int = 60
    CHALLENGE_SCORE_RATE_LIMIT: int = 30
    CHALLENGE_SCORE_RATE_WINDOW_SECONDS: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
