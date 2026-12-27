from typing import Any

from fastapi import HTTPException, status
from kronlearn_shared.security import AuthUser, decode_rs256_token, introspect_kroniam_token, load_public_key_cached

from app.core.config import get_settings
from app.core.security.key_loader import DEFAULT_PUBLIC_KEY_PATH


def _resolve_public_key_pem() -> str:
    settings = get_settings()
    if settings.JWT_PUBLIC_KEY:
        return settings.JWT_PUBLIC_KEY
    key_path = settings.JWT_PUBLIC_KEY_PATH or DEFAULT_PUBLIC_KEY_PATH
    return load_public_key_cached(key_path)


def verify_jwt_and_get_user(token: str) -> AuthUser:
    """Verifica el token Bearer con KronIAM (RFC 7662, obligatorio en prod) o RS256 local en pruebas."""
    settings = get_settings()
    if settings.KRONIAM_SERVER_URL and settings.KRONIAM_API_CLIENT_ID and settings.KRONIAM_API_CLIENT_SECRET:
        return introspect_kroniam_token(
            token,
            server_url=settings.KRONIAM_SERVER_URL,
            client_id=settings.KRONIAM_API_CLIENT_ID,
            client_secret=settings.KRONIAM_API_CLIENT_SECRET,
            resource=settings.KRONIAM_RESOURCE,
            issuer=settings.KRONIAM_ISSUER or None,
            allowed_organizations=settings.KRONIAM_ALLOWED_ORGANIZATIONS,
            admin_subs=settings.KRONIAM_ADMIN_SUBS,
        )
    if settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KronIAM es obligatorio en producción (faltan KRONIAM_SERVER_URL/CLIENT_ID/CLIENT_SECRET)",
        )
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
        "organization": user.organization,
    }
