"""Clientes HTTP asíncronos resilientes hacia servicios vecinos."""

import logging
from typing import Any

import httpx
from kronlearn_shared.observability import get_trace_id

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class ServiceClients:
    """Encapsula llamadas HTTP asíncronas con propagación de Bearer y X-Trace-ID."""

    @staticmethod
    def _headers(token: str) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {token}"}
        trace_id = get_trace_id()
        if trace_id:
            headers["X-Trace-ID"] = trace_id
        return headers

    @classmethod
    async def _get_json(cls, url: str, token: str, default: Any) -> Any:
        settings = get_settings()
        try:
            async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
                resp = await client.get(url, headers=cls._headers(token))
                if resp.status_code == 200:
                    return resp.json()
                logger.warning("GET %s respondió %s", url, resp.status_code)
        except Exception as exc:
            logger.warning("Error consultando %s: %s", url, exc)
        return default

    @classmethod
    async def get_profile(cls, token: str) -> dict[str, Any]:
        settings = get_settings()
        return await cls._get_json(f"{settings.PROFILE_URL}/api/v1/profile/me", token, {})

    @classmethod
    async def get_points(cls, token: str) -> int:
        settings = get_settings()
        data = await cls._get_json(f"{settings.GAMIFICATION_URL}/api/v1/gamification/points/me", token, {})
        return int(data.get("total_points", 0) or 0)

    @classmethod
    async def get_levels(cls, token: str) -> list[dict[str, Any]]:
        settings = get_settings()
        data = await cls._get_json(f"{settings.LEVELS_URL}/api/v1/levels/me", token, [])
        return data if isinstance(data, list) else []

    @classmethod
    async def get_user_certificates(cls, token: str) -> list[dict[str, Any]]:
        settings = get_settings()
        data = await cls._get_json(f"{settings.CERTIFICATES_URL}/certificates/me", token, [])
        return data if isinstance(data, list) else []

    @classmethod
    async def issue_certificate(cls, token: str, payload: dict[str, Any]) -> dict[str, Any]:
        settings = get_settings()
        try:
            async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
                resp = await client.post(
                    f"{settings.CERTIFICATES_URL}/certificates/",
                    json=payload,
                    headers=cls._headers(token),
                )
                if resp.status_code in (200, 201):
                    return resp.json()
                logger.warning("POST certificates respondió %s: %s", resp.status_code, resp.text)
        except Exception as exc:
            logger.error("Error emitiendo certificado: %s", exc)
        return {}
