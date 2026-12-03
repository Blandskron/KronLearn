"""Validación de llamadas internas de servicios mediante X-API-KEY (tiempo constante)."""

from fastapi import Header
from kronlearn_shared.security import APIKeyValidator

from app.core.config import settings


def verify_service_api_key(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
    internal_keys = [k.strip() for k in (settings.INTERNAL_API_KEYS or "").split(",") if k.strip()]
    validator = APIKeyValidator(
        [
            *internal_keys,
            settings.IA_COACHING_TOKEN,
            settings.IA_EVALUATION_TOKEN,
            settings.IA_CURRICULUM_TOKEN,
            settings.IA_AUTH_TOKEN,
            settings.IA_LEVELS_TOKEN,
            settings.IA_CHALLENGES_TOKEN,
        ]
    )
    return validator.verify(x_api_key)
