"""Autenticación JWT RS256 y validación X-API-KEY delegadas a kronlearn_shared."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency

from app.core.config import get_settings

settings = get_settings()
get_current_user = create_jwt_dependency(public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH)


def verify_internal_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    cfg = get_settings()
    raw_keys = [k.strip() for k in cfg.INTERNAL_API_KEYS.split(",") if k.strip()]
    for extra in (cfg.IA_LEVELS_TOKEN, cfg.IA_CURRICULUM_TOKEN):
        if extra and extra.strip():
            raw_keys.append(extra.strip())
    return APIKeyValidator(raw_keys).as_dependency()(x_api_key=x_api_key)


def get_internal_api_key_dep():
    return verify_internal_api_key


__all__ = ["AuthUser", "get_current_user", "get_internal_api_key_dep", "verify_internal_api_key"]
