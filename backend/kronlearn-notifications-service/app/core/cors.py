# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""CORS de KronLearn-Core-Notifications-Service: orígenes desde ``CORS_ALLOW_ORIGINS`` (CSV)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config

from app.core.config import get_settings


def configure_cors(app: FastAPI) -> None:
    cfg = build_cors_config(get_settings().cors_origins, allow_credentials=True)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allow_origins,
        allow_credentials=cfg.allow_credentials,
        allow_methods=cfg.allow_methods,
        allow_headers=cfg.allow_headers,
    )
