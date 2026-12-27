import os
from functools import lru_cache
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.APP_NAME: str = os.getenv("APP_NAME", "fastapi-certificates")
        self.ENV: str = os.getenv("APP_ENV") or os.getenv("ENV", "dev")
        self.APP_BASE_URL: str = os.getenv("APP_BASE_URL", "http://localhost:4200")

        # Directorios de almacenamiento y recursos
        self.STORAGE_DIR: str = os.getenv("STORAGE_DIR", os.path.join(BASE_DIR, "data", "certificates"))
        self.STATIC_DIR: str = os.getenv("STATIC_DIR", os.path.join(BASE_DIR, "app", "static"))
        self.TEMPLATE_DIR: str = os.getenv("TEMPLATE_DIR", os.path.join(BASE_DIR, "app", "templates", "certificates"))
        self.KEYS_DIR: str = os.path.join(BASE_DIR, "keys")

        # PostgreSQL
        self.POSTGRES_USER: str | None = os.getenv("POSTGRES_USER")
        self.POSTGRES_PASSWORD: str | None = os.getenv("POSTGRES_PASSWORD")
        self.POSTGRES_DB: str | None = os.getenv("POSTGRES_DB")
        self.POSTGRES_HOST: str | None = os.getenv("POSTGRES_HOST")
        self.POSTGRES_PORT: str | None = os.getenv("POSTGRES_PORT", "5432")
        self._explicit_db_url: str | None = os.getenv("DATABASE_URL")

        # KronIAM (RFC 7662), JWT (solo pruebas) y claves internas
        self.JWT_PUBLIC_KEY: str | None = os.getenv("JWT_PUBLIC_KEY")
        self.JWT_PUBLIC_KEY_PATH: str = os.path.abspath(
            os.getenv("JWT_PUBLIC_KEY_PATH", os.path.join(self.KEYS_DIR, "jwt_public.pem"))
        )
        self.JWT_ALG: str = os.getenv("JWT_ALG", "RS256")
        self.KRONIAM_SERVER_URL: str = os.getenv("KRONIAM_SERVER_URL", "")
        self.KRONIAM_ISSUER: str = os.getenv("KRONIAM_ISSUER", "")
        self.KRONIAM_RESOURCE: str = os.getenv("KRONIAM_RESOURCE", "http://localhost:4200")
        self.KRONIAM_API_CLIENT_ID: str = os.getenv("KRONIAM_API_CLIENT_ID", "")
        self.KRONIAM_API_CLIENT_SECRET: str = os.getenv("KRONIAM_API_CLIENT_SECRET", "")
        self.KRONIAM_ALLOWED_ORGANIZATIONS: str = os.getenv("KRONIAM_ALLOWED_ORGANIZATIONS", "")
        self.KRONIAM_ADMIN_SUBS: str = os.getenv("KRONIAM_ADMIN_SUBS", "")
        self.INTERNAL_API_KEYS: str = os.getenv("INTERNAL_API_KEYS", "")

    @property
    def is_production(self) -> bool:
        return self.ENV.strip().lower() in {"prod", "production"}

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
