from typing import Any

from fastapi import HTTPException, status
from kronlearn_shared.security import AuthUser, introspect_kroniam_token

from app.core.config import get_settings


def verify_jwt_and_get_user(token: str, *, allow_service_subjects: bool = False) -> AuthUser:
    """Verifica el token Bearer mediante introspección KronIAM (RFC 7662), fallando cerrado (503) si falta configuración."""
    settings = get_settings()
    if not (settings.KRONIAM_SERVER_URL and settings.KRONIAM_API_CLIENT_ID and settings.KRONIAM_API_CLIENT_SECRET):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KronIAM no está configurado (faltan KRONIAM_SERVER_URL/CLIENT_ID/CLIENT_SECRET)",
        )
    return introspect_kroniam_token(
        token,
        server_url=settings.KRONIAM_SERVER_URL,
        client_id=settings.KRONIAM_API_CLIENT_ID,
        client_secret=settings.KRONIAM_API_CLIENT_SECRET,
        resource=settings.KRONIAM_RESOURCE,
        issuer=settings.KRONIAM_ISSUER or None,
        allowed_organizations=settings.KRONIAM_ALLOWED_ORGANIZATIONS,
        admin_subs=settings.KRONIAM_ADMIN_SUBS,
        allow_service_subjects=allow_service_subjects,
    )


def verify_jwt_and_get_payload(token: str, *, allow_service_subjects: bool = False) -> dict[str, Any]:
    """Devuelve claims normalizados como dict usando kronlearn-shared."""
    user = verify_jwt_and_get_user(token, allow_service_subjects=allow_service_subjects)
    return {
        "sub": user.user_ref,
        "user_id": user.user_ref,
        "email": user.email,
        "username": user.username,
        "groups": list(user.scopes),
        "scopes": list(user.scopes),
        "organization": user.organization,
        "subject_type": user.subject_type,
    }
