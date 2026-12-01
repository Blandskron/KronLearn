"""Autenticación JWT RS256 y validación X-API-KEY delegadas a kronlearn_shared."""

from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency

from app.core.config import get_settings

settings = get_settings()
get_current_user = create_jwt_dependency(public_key_path=settings.JWT_PUBLIC_KEY_PATH)


def get_internal_api_key_dep():
    cfg = get_settings()
    keys = [k for k in (cfg.INTERNAL_API_KEYS.split(",") + [cfg.IA_LEVELS_TOKEN]) if k]
    return APIKeyValidator(keys).as_dependency()


__all__ = ["AuthUser", "get_current_user", "get_internal_api_key_dep"]
