# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""Configuración del KronLearn-Core-Notifications-Service.

- ``INTERNAL_API_KEYS``: entradas ``servicio:secreto`` separadas por comas. Identifican al emisor de cada
  aviso (``gamification:…``, ``challenges:…``) y al orquestador ARCO (``profile:…``). Obligatoria en
  producción: sin ella ningún servicio puede enviar avisos.
- ``CORS_ALLOW_ORIGINS``: lista CSV de orígenes permitidos.
- ``METRICS_TOKEN``: si se define, ``GET /metrics`` exige ``Authorization: Bearer <token>``.
"""

from functools import lru_cache
from typing import List

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

_PROD_ENVS = {"prod", "production"}


class Settings(BaseSettings):
    PROJECT_NAME: str = "KronLearn-Core-Notifications-Service"
    DESCRIPTION: str = "Microservicio para gestión de notificaciones"
    APP_ENV: str = Field(default="dev", validation_alias=AliasChoices("APP_ENV", "ENV"))

    API_PREFIX: str = "/api/v1"

    # --- DB ---
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432

    # --- KronIAM (RFC 7662) ---
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""

    # --- Seguridad inter-servicio y operación ---
    INTERNAL_API_KEYS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"
    METRICS_TOKEN: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False, populate_by_name=True)

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in _PROD_ENVS

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in (self.CORS_ALLOW_ORIGINS or "").split(",") if o.strip()]

    @property
    def database_url(self) -> URL:
        """URL con credenciales escapadas: una contraseña con '@' o '/' no rompe la conexión."""
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=int(self.POSTGRES_PORT),
            database=self.POSTGRES_DB,
        )

    @property
    def has_kroniam_introspection(self) -> bool:
        return bool(
            self.KRONIAM_SERVER_URL.strip()
            and self.KRONIAM_API_CLIENT_ID.strip()
            and self.KRONIAM_API_CLIENT_SECRET.strip()
        )

    @model_validator(mode="after")
    def _require_internal_keys_in_production(self) -> "Settings":
        if self.is_production and not self.INTERNAL_API_KEYS.strip() and not self.has_kroniam_introspection:
            raise ValueError("INTERNAL_API_KEYS o introspección KronIAM es obligatoria en producción")
        return self


@lru_cache()
def get_settings() -> Settings:
    return Settings()
