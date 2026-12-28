import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config


def setup_cors(app: FastAPI):
    """Configura CORS estricto desde variables de entorno."""
    raw = os.getenv("CORS_ALLOW_ORIGINS", os.getenv("CORS_ALLOWED_ORIGINS", ""))
    cfg = build_cors_config(raw, allow_credentials=True)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allow_origins,
        allow_credentials=cfg.allow_credentials,
        allow_methods=cfg.allow_methods,
        allow_headers=cfg.allow_headers,
    )
