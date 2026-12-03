# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""Helper centralizado para emisión y limpieza consistente de cookies JWT."""

from datetime import timedelta
from django.conf import settings


def get_cookie_settings() -> dict:
    """Resuelve los parámetros de cookies desde settings.SIMPLE_JWT."""
    jwt_cfg = getattr(settings, "SIMPLE_JWT", {})
    refresh_lifetime = jwt_cfg.get("REFRESH_TOKEN_LIFETIME", timedelta(days=7))
    access_lifetime = jwt_cfg.get("ACCESS_TOKEN_LIFETIME", timedelta(minutes=15))
    return {
        "access_name": jwt_cfg.get("AUTH_COOKIE", "access_token"),
        "refresh_name": jwt_cfg.get("AUTH_COOKIE_REFRESH", "refresh_token"),
        "secure": jwt_cfg.get("AUTH_COOKIE_SECURE", not settings.DEBUG),
        "httponly": jwt_cfg.get("AUTH_COOKIE_HTTP_ONLY", True),
        "samesite": jwt_cfg.get("AUTH_COOKIE_SAMESITE", "Lax"),
        "access_max_age": int(access_lifetime.total_seconds()),
        "refresh_max_age": int(refresh_lifetime.total_seconds()),
    }


def set_auth_cookies(response, *, refresh_token: str | None = None) -> None:
    """Configura la cookie HttpOnly del refresh token con atributos consistentes."""
    cfg = get_cookie_settings()
    if refresh_token:
        response.set_cookie(
            key=cfg["refresh_name"],
            value=refresh_token,
            max_age=cfg["refresh_max_age"],
            path="/",
            httponly=cfg["httponly"],
            secure=cfg["secure"],
            samesite=cfg["samesite"],
        )


def clear_auth_cookies(response) -> None:
    """Elimina cookies de sesión con los mismos atributos de path y samesite."""
    cfg = get_cookie_settings()
    response.delete_cookie(cfg["access_name"], path="/", samesite=cfg["samesite"])
    response.delete_cookie(cfg["refresh_name"], path="/", samesite=cfg["samesite"])
