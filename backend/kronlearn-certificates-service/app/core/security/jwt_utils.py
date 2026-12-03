from typing import Any

from kronlearn_shared.security.jwt import AuthUser, decode_rs256_token, load_public_key_cached

from app.core.config import get_settings
from app.core.security.key_loader import DEFAULT_PUBLIC_KEY_PATH


def _resolve_public_key_pem() -> str:
    settings = get_settings()
    if settings.JWT_PUBLIC_KEY:
        return settings.JWT_PUBLIC_KEY
    key_path = settings.JWT_PUBLIC_KEY_PATH or DEFAULT_PUBLIC_KEY_PATH
    return load_public_key_cached(key_path)


def verify_jwt_and_get_user(token: str) -> AuthUser:
    """Verifica el JWT RS256 usando kronlearn-shared (caché + rechazo de refresh tokens)."""
    return decode_rs256_token(token, _resolve_public_key_pem())


def verify_jwt_and_get_payload(token: str) -> dict[str, Any]:
    """Compatibilidad: devuelve claims normalizados como dict usando kronlearn-shared."""
    user = verify_jwt_and_get_user(token)
    return {
        "sub": user.user_ref,
        "user_id": user.user_ref,
        "email": user.email,
        "username": user.username,
        "groups": list(user.scopes),
        "scopes": list(user.scopes),
    }
