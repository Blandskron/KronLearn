"""Autenticación KronIAM (RFC 7662), cuentas de servicio y claves internas delegadas a kronlearn_shared."""

from collections.abc import Callable, Iterable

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


def require_service(allowed: Callable[[], Iterable[str]]):
    """Dependencia: cuenta de servicio/agente KronIAM (``service.*``) o ``X-API-KEY`` de ``allowed``.

    Los tokens heredados ``IA_*_TOKEN`` ya no se aceptan.
    """

    def _verify(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    ) -> str:
        cfg = get_settings()
        return verify_internal_caller(
            x_api_key=x_api_key,
            credentials=credentials,
            valid_keys=cfg.INTERNAL_API_KEYS,
            kroniam_config={
                "server_url": cfg.KRONIAM_SERVER_URL,
                "client_id": cfg.KRONIAM_API_CLIENT_ID,
                "client_secret": cfg.KRONIAM_API_CLIENT_SECRET,
                "resource": cfg.KRONIAM_RESOURCE,
                "issuer": cfg.KRONIAM_ISSUER or None,
                "allowed_organizations": cfg.KRONIAM_ALLOWED_ORGANIZATIONS,
                "admin_subs": cfg.KRONIAM_ADMIN_SUBS,
            },
            allowed_services=allowed(),
            forbidden_detail_factory=lambda caller: {
                "code": "service_forbidden",
                "message": f"El servicio {caller} no puede hacer esta operación",
            },
        )

    return _verify


__all__ = ["AuthUser", "get_current_user", "require_service"]
