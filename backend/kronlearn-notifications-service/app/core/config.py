# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""
Configuración del KronLearn-Core-Notifications-Service.

CORS:
- CORS_ALLOW_ORIGINS en .env → lista CSV, ejemplo:
  CORS_ALLOW_ORIGINS="http://localhost:4200,http://127.0.0.1:4200"

JWT:
- Usa RS256 por defecto (clave pública en ruta definida).
- Compatible con expansión a otros algoritmos si es necesario.
"""

import os
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    PROJECT_NAME: str = "KronLearn-Core-Notifications-Service"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "Microservicio para gestión de notificaciones"
    APP_ENV: str = os.getenv("APP_ENV", "dev")

    API_PREFIX: str = "/api/v1"

    # --- DB ---
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432

    # --- JWT ---
    JWT_PUBLIC_KEY_PATH: str = Field(..., description="Ruta a la clave pública PEM")
    JWT_ALG: str = "RS256"

    # --- IA Tokens & Internal API Keys ---
    INTERNAL_API_KEYS: str = ""
    IA_COACHING_TOKEN: str = ""
    IA_EVALUATION_TOKEN: str = ""
    IA_CURRICULUM_TOKEN: str = ""
    IA_AUTH_TOKEN: str = ""
    IA_LEVELS_TOKEN: str = ""
    IA_CHALLENGES_TOKEN: str = ""

    # --- CORS ---
    CORS_ALLOW_ORIGINS: str = os.getenv("CORS_ALLOW_ORIGINS", "")

    # pydantic-settings
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # --------- Helpers ---------
    @property
    def cors_origins(self) -> List[str]:
        raw = (self.CORS_ALLOW_ORIGINS or "").strip()
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
