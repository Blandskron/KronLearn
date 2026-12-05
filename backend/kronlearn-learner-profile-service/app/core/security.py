"""Autenticación JWT RS256 y validación X-API-KEY delegadas a kronlearn_shared."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency

from app.core.config import get_settings

# La ruta se resuelve en cada petición (no al importar), como en activities-service.
get_current_user = create_jwt_dependency(public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH)


def get_internal_api_key_dep():
    def _verify_internal_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
        cfg = get_settings()
        keys = [k for k in cfg.INTERNAL_API_KEYS.split(",") if k.strip()]
        return APIKeyValidator(keys).verify(x_api_key)

    return _verify_internal_key


__all__ = ["AuthUser", "get_current_user", "get_internal_api_key_dep"]
