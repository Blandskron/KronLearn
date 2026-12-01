# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Configuración de CORS para KronLearn-Core-Notifications-Service.

Lee los orígenes desde settings.CORS_ALLOW_ORIGINS (CSV).
En entornos no productivos, permite '*' como fallback.
"""

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from app.core.config import settings


def configure_cors(app: FastAPI) -> None:
    cors_origins = settings.cors_origins or (
        ["*"] if settings.APP_ENV.lower() != "prod" else []
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
