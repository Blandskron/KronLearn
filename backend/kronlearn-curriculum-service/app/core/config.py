from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de KRONLEARN-CURRICULUM-SERVICE (Motor Curricular: Diseño de Ruta y Rúbricas)."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Curriculum-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./curriculum.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TEMPERATURE: float = 0.4
    OPENAI_MAX_TOKENS: int = 2000

    LEVELS_URL: str = "http://levels:8003"
    IA_CURRICULUM_TOKEN: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
