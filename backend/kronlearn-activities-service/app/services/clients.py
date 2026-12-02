"""Clientes HTTP asíncronos resilientes hacia servicios vecinos (con pooling compartido)."""

from typing import Any

from kronlearn_shared.http import InternalServiceClient, ServiceResult

from app.core.config import get_settings


class ServiceClients:
    """Encapsula llamadas HTTP asíncronas con pooling, propagación de Bearer, X-API-KEY y X-Trace-ID."""

    _http: InternalServiceClient | None = None

    @classmethod
    def _client(cls) -> InternalServiceClient:
        if cls._http is None:
            cls._http = InternalServiceClient(timeout_seconds=get_settings().HTTP_TIMEOUT_SECONDS)
        return cls._http

    @classmethod
    async def aclose(cls) -> None:
        if cls._http is not None:
            await cls._http.aclose()
            cls._http = None

    @classmethod
    async def get_profile(cls, token: str) -> ServiceResult[dict[str, Any]]:
        settings = get_settings()
        return await cls._client().get_json(f"{settings.PROFILE_URL}/api/v1/profile/me", token=token, default={})

    @classmethod
    async def get_points(cls, token: str) -> ServiceResult[int]:
        settings = get_settings()
        res = await cls._client().get_json(
            f"{settings.GAMIFICATION_URL}/api/v1/gamification/points/me",
            token=token,
            default={},
        )
        pts = int((res.data or {}).get("total_points", 0) or 0) if isinstance(res.data, dict) else 0
        return ServiceResult(
            ok=res.ok,
            data=pts,
            status_code=res.status_code,
            degraded=res.degraded,
            error=res.error,
        )

    @classmethod
    async def get_levels(cls, token: str) -> ServiceResult[list[dict[str, Any]]]:
        settings = get_settings()
        res = await cls._client().get_json(f"{settings.LEVELS_URL}/api/v1/levels/me", token=token, default=[])
        items = res.data if isinstance(res.data, list) else []
        return ServiceResult(
            ok=res.ok,
            data=items,
            status_code=res.status_code,
            degraded=res.degraded,
            error=res.error,
        )

    @classmethod
    async def get_user_certificates(cls, token: str) -> ServiceResult[list[dict[str, Any]]]:
        settings = get_settings()
        res = await cls._client().get_json(f"{settings.CERTIFICATES_URL}/certificates/me", token=token, default=[])
        items = res.data if isinstance(res.data, list) else []
        return ServiceResult(
            ok=res.ok,
            data=items,
            status_code=res.status_code,
            degraded=res.degraded,
            error=res.error,
        )
