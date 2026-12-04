from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del servicio unificado KRONLEARN-LEVELS-SERVICE."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Levels-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./levels.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    INTERNAL_API_KEYS: str = ""

    GAMIFICATION_URL: str = "http://gamification:8002"
    CERTIFICATES_URL: str = "http://certificates:8008"
    NOTIFICATIONS_URL: str = "http://notifications:8005"
    EVALUATION_URL: str = "http://evaluation:8006"
    ACTIVITIES_URL: str = "http://activities:8004"
    IA_LEVELS_TOKEN: str = ""
    IA_CURRICULUM_TOKEN: str = ""

    POINTS_PER_LEVEL: int = 50
    POINTS_COURSE_BONUS: int = 200


@lru_cache
def get_settings() -> Settings:
    return Settings()
