import os
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from app.core.config import get_settings

settings = get_settings()


def setup_cors(app: FastAPI):
    """Configura CORS según entorno y variables .env"""
    allowed_origins = (
        ["*"] if settings.ENV == "dev"
        else os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if os.getenv("CORS_ALLOWED_ORIGINS") else []
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
