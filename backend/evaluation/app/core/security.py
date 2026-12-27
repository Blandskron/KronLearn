"""Autenticación KronIAM (RFC 7662) y X-API-KEY interna delegadas a kronlearn_shared."""

from collections.abc import Callable, Iterable

from fastapi import Header, HTTPException, status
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


def verify_internal_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    cfg = get_settings()
    keys = [k.strip() for k in cfg.INTERNAL_API_KEYS.split(",") if k.strip()]
    if cfg.IA_EVALUATION_TOKEN and cfg.IA_EVALUATION_TOKEN.strip():
        keys.append(cfg.IA_EVALUATION_TOKEN.strip())
    return APIKeyValidator(keys).as_dependency()(x_api_key=x_api_key)


def require_service(allowed: Callable[[], Iterable[str]]):
    """Dependencia: `X-API-KEY` de un servicio de `allowed` (identidad `servicio:secreto`, sin tokens IA_*)."""

    def _verify(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
        caller = APIKeyValidator(get_settings().INTERNAL_API_KEYS).verify_service(x_api_key)
        if caller not in set(allowed()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "service_forbidden", "message": f"El servicio {caller} no puede hacer esta operación"},
            )
        return caller

    return _verify


__all__ = ["AuthUser", "get_current_user", "require_service", "verify_internal_api_key"]
