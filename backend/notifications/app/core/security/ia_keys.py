"""Validación de llamadas internas mediante X-API-KEY (tiempo constante) e identificación del emisor."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator

from app.core.config import get_settings


def verify_service_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    """Valida la clave contra ``INTERNAL_API_KEYS`` y devuelve el servicio emisor (``unknown`` sin prefijo).

    ``401`` sin clave, ``403`` con clave inválida y ``503`` si no hay claves configuradas. Los tokens
    heredados ``IA_*_TOKEN`` ya no se aceptan.
    """
    return APIKeyValidator(get_settings().INTERNAL_API_KEYS).verify_service(x_api_key)
