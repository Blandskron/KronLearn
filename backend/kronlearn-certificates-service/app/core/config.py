import os
from functools import lru_cache
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

load_dotenv()


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "fastapi-certificates")
    ENV: str = os.getenv("ENV", "dev")
    APP_BASE_URL: str = os.getenv("APP_BASE_URL", "http://localhost:8008")

    # Directorios de almacenamiento y recursos
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", os.path.join(BASE_DIR, "data", "certificates"))
    STATIC_DIR: str = os.getenv("STATIC_DIR", os.path.join(BASE_DIR, "app", "static"))
    TEMPLATE_DIR: str = os.getenv("TEMPLATE_DIR", os.path.join(BASE_DIR, "app", "templates", "certificates"))
    KEYS_DIR: str = os.path.join(BASE_DIR, "keys")

    # PostgreSQL
    POSTGRES_USER: str | None = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD: str | None = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_DB: str | None = os.getenv("POSTGRES_DB")
    POSTGRES_HOST: str | None = os.getenv("POSTGRES_HOST")
    POSTGRES_PORT: str | None = os.getenv("POSTGRES_PORT", "5432")
    _explicit_db_url: str | None = os.getenv("DATABASE_URL")

    # JWT
    JWT_PUBLIC_KEY: str | None = os.getenv("JWT_PUBLIC_KEY")

    # Resolución absoluta del path desde .env (si no, usa KEYS_DIR/public.pem)
    JWT_PUBLIC_KEY_PATH: str = os.path.abspath(
        os.getenv("JWT_PUBLIC_KEY_PATH", os.path.join(KEYS_DIR, "public.pem"))
    )

    JWT_ALG: str = os.getenv("JWT_ALG", "RS256")
    INTERNAL_API_KEYS: str = os.getenv("INTERNAL_API_KEYS", "")

    @property
    def DATABASE_URL(self) -> str:
        if self.POSTGRES_USER and self.POSTGRES_PASSWORD and self.POSTGRES_DB and self.POSTGRES_HOST:
            return (
                f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        if self._explicit_db_url:
            return self._explicit_db_url
        return f"sqlite:///{os.path.join(BASE_DIR, 'data', 'certificates.db')}"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
