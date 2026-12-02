"""Autenticación JWT RS256 y autorización RBAC/interna delegada a kronlearn_shared."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from kronlearn_shared.security import (
    AuthUser,
    create_internal_or_admin_dependency,
    decode_rs256_token,
    load_public_key_cached,
)

from app.core.config import get_settings

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales Bearer requeridas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    settings = get_settings()
    pem = load_public_key_cached(settings.JWT_PUBLIC_KEY_PATH)
    return decode_rs256_token(credentials.credentials, pem)


def _valid_internal_keys() -> list[str]:
    settings = get_settings()
    raw = [settings.INTERNAL_API_KEYS, settings.IA_ACTIVITIES_TOKEN]
    keys: list[str] = []
    for entry in raw:
        keys.extend(k.strip() for k in entry.split(",") if k.strip())
    return keys


require_internal_or_admin = create_internal_or_admin_dependency(
    public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH,
    valid_keys_provider=_valid_internal_keys,
)

__all__ = ["AuthUser", "get_current_user", "require_internal_or_admin"]
