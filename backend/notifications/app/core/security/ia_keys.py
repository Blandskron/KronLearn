"""Validación de llamadas internas mediante cuenta de servicio KronIAM (Bearer) o X-API-KEY."""

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials
from kronlearn_shared.security import verify_internal_caller
from kronlearn_shared.security.kroniam import _bearer_scheme

from app.core.config import get_settings


def verify_service_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
) -> str:
    """Valida la llamada interna vía cuenta de servicio/agente KronIAM (``service.*``) o ``INTERNAL_API_KEYS``.

    Devuelve el servicio emisor (``unknown`` para claves estáticas sin prefijo). Rechaza cuentas humanas
    con ``401`` y tokens sin rol ``service.*`` con ``403``. Los tokens heredados ``IA_*_TOKEN`` no se aceptan.
    """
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
    )
