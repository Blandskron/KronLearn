from functools import lru_cache
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Project
    PROJECT_NAME: str = "KronLearn-Core-Gamification-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    # Database
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str = "gamification_kronlearn_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: str = "5432"

    @property
    def DATABASE_URL(self) -> str:
        """URL de conexión SQLAlchemy."""
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # JWT & Seguridad
    JWT_ALG: str = "RS256"
    PUBLIC_KEY_PATH: str = Field(
        default="./app/keys/jwt_public.pem",
        validation_alias=AliasChoices("JWT_PUBLIC_KEY_PATH", "PUBLIC_KEY_PATH"),
    )
    INTERNAL_API_KEYS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Singleton de configuración."""
    return Settings()
