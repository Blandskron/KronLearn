"""Autenticación JWT RS256 y X-API-KEY interna delegadas a kronlearn_shared."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency

from app.core.config import get_settings

get_current_user = create_jwt_dependency(public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH)


def verify_internal_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    cfg = get_settings()
    keys = [k.strip() for k in cfg.INTERNAL_API_KEYS.split(",") if k.strip()]
    if cfg.IA_CURRICULUM_TOKEN and cfg.IA_CURRICULUM_TOKEN.strip():
        keys.append(cfg.IA_CURRICULUM_TOKEN.strip())
    return APIKeyValidator(keys).as_dependency()(x_api_key=x_api_key)


__all__ = ["AuthUser", "get_current_user", "verify_internal_api_key"]
