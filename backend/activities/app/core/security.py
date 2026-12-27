"""Autenticación KronIAM (RFC 7662) y autorización RBAC/interna delegada a kronlearn_shared."""

from kronlearn_shared.security import (
    AuthUser,
    create_auth_dependency,
    create_internal_or_admin_dependency,
)

from app.core.config import get_settings

get_current_user = create_auth_dependency(
    server_url_provider=lambda: get_settings().KRONIAM_SERVER_URL,
    client_id_provider=lambda: get_settings().KRONIAM_API_CLIENT_ID,
    client_secret_provider=lambda: get_settings().KRONIAM_API_CLIENT_SECRET,
    resource_provider=lambda: get_settings().KRONIAM_RESOURCE,
    issuer_provider=lambda: get_settings().KRONIAM_ISSUER or None,
    allowed_organizations_provider=lambda: get_settings().KRONIAM_ALLOWED_ORGANIZATIONS,
    admin_subs_provider=lambda: get_settings().KRONIAM_ADMIN_SUBS,
    public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH,
    is_production_provider=lambda: get_settings().ENV.strip().lower() in {"prod", "production"},
)


def _valid_internal_keys() -> list[str]:
    settings = get_settings()
    raw = [settings.INTERNAL_API_KEYS, settings.IA_ACTIVITIES_TOKEN]
    keys: list[str] = []
    for entry in raw:
        keys.extend(k.strip() for k in entry.split(",") if k.strip())
    return keys


def _kroniam_config() -> dict[str, str | None]:
    settings = get_settings()
    return {
        "server_url": settings.KRONIAM_SERVER_URL,
        "client_id": settings.KRONIAM_API_CLIENT_ID,
        "client_secret": settings.KRONIAM_API_CLIENT_SECRET,
        "resource": settings.KRONIAM_RESOURCE,
        "issuer": settings.KRONIAM_ISSUER or None,
        "allowed_organizations": settings.KRONIAM_ALLOWED_ORGANIZATIONS,
        "admin_subs": settings.KRONIAM_ADMIN_SUBS,
    }


require_internal_or_admin = create_internal_or_admin_dependency(
    public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH,
    valid_keys_provider=_valid_internal_keys,
    kroniam_config_provider=_kroniam_config,
)

__all__ = ["AuthUser", "get_current_user", "require_internal_or_admin"]
