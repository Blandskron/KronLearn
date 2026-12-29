"""Autenticación KronIAM (RFC 7662), cuentas de servicio y API Key interna delegadas a kronlearn_shared."""

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials
from kronlearn_shared.security import AuthUser, create_auth_dependency, verify_internal_caller
from kronlearn_shared.security.kroniam import _bearer_scheme

from app.core.config import get_settings

get_current_user = create_auth_dependency(
    server_url_provider=lambda: get_settings().KRONIAM_SERVER_URL,
    client_id_provider=lambda: get_settings().KRONIAM_API_CLIENT_ID,
    client_secret_provider=lambda: get_settings().KRONIAM_API_CLIENT_SECRET,
    resource_provider=lambda: get_settings().KRONIAM_RESOURCE,
    issuer_provider=lambda: get_settings().KRONIAM_ISSUER or None,
    allowed_organizations_provider=lambda: get_settings().KRONIAM_ALLOWED_ORGANIZATIONS,
    admin_subs_provider=lambda: get_settings().KRONIAM_ADMIN_SUBS,
)


def require_internal_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
) -> str:
    """Valida llamadas internas por cuenta de servicio/agente KronIAM (Bearer) o X-API-KEY."""
    settings = get_settings()
    valid_keys = [k.strip() for k in settings.INTERNAL_API_KEYS.split(",") if k.strip()]
    if settings.IA_CHALLENGES_TOKEN.strip():
        valid_keys.append(settings.IA_CHALLENGES_TOKEN.strip())
    return verify_internal_caller(
        x_api_key=x_api_key,
        credentials=credentials,
        valid_keys=valid_keys,
        kroniam_config={
            "server_url": settings.KRONIAM_SERVER_URL,
            "client_id": settings.KRONIAM_API_CLIENT_ID,
            "client_secret": settings.KRONIAM_API_CLIENT_SECRET,
            "resource": settings.KRONIAM_RESOURCE,
            "issuer": settings.KRONIAM_ISSUER or None,
            "allowed_organizations": settings.KRONIAM_ALLOWED_ORGANIZATIONS,
            "admin_subs": settings.KRONIAM_ADMIN_SUBS,
        },
    )


__all__ = ["AuthUser", "get_current_user", "require_internal_api_key"]
