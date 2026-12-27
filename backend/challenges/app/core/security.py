"""Autenticación KronIAM (RFC 7662) y API Key interna delegada a kronlearn_shared."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator, AuthUser, create_auth_dependency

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


def require_internal_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    """Valida X-API-KEY inter-servicio en tiempo constante leyendo configuración activa."""
    settings = get_settings()
    valid_keys = [k.strip() for k in settings.INTERNAL_API_KEYS.split(",") if k.strip()]
    if settings.IA_CHALLENGES_TOKEN.strip():
        valid_keys.append(settings.IA_CHALLENGES_TOKEN.strip())
    validator = APIKeyValidator(valid_keys)
    return validator.verify(x_api_key)


__all__ = ["AuthUser", "get_current_user", "require_internal_api_key"]
