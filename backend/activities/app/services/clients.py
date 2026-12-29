"""Clientes HTTP asíncronos resilientes hacia servicios vecinos (con pooling compartido)."""

import logging
from datetime import datetime
from typing import Any

from kronlearn_shared.contracts import StudyEventContract, gamification_url, learning_paths_url, profile_url
from kronlearn_shared.http import InternalServiceClient, ServiceResult
from kronlearn_shared.security import aresolve_internal_auth

from app.core.config import get_settings

logger = logging.getLogger(__name__)

SERVICE_NAME = "activities"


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
        """Resumen mínimo del perfil (ProfileSummaryContract): tema, idioma, nivel, ritmo y estado."""
        settings = get_settings()
        return await cls._client().get_json(profile_url(settings.PROFILE_URL, "summary_me"), token=token, default={})

    @classmethod
    async def get_points_balance(cls, token: str) -> ServiceResult[dict[str, Any]]:
        """Saldo con rango (PointsBalanceContract). Gamificación es la única fuente de rangos."""
        settings = get_settings()
        res = await cls._client().get_json(
            gamification_url(settings.GAMIFICATION_URL, "balance_me"), token=token, default={}
        )
        data = res.data if isinstance(res.data, dict) else {}
        return ServiceResult(ok=res.ok, data=data, status_code=res.status_code, degraded=res.degraded, error=res.error)

    @classmethod
    async def get_badges(cls, token: str) -> ServiceResult[dict[str, Any]]:
        """Catálogo de insignias con el estado del usuario (BadgesContract)."""
        settings = get_settings()
        res = await cls._client().get_json(
            gamification_url(settings.GAMIFICATION_URL, "badges_me"), token=token, default={}
        )
        data = res.data if isinstance(res.data, dict) else {}
        return ServiceResult(ok=res.ok, data=data, status_code=res.status_code, degraded=res.degraded, error=res.error)

    @classmethod
    async def post_study_event(cls, user_ref: str, activity_id: str, occurred_at: datetime) -> None:
        """Informa a gamificación que el usuario completó una actividad (cuenta para la racha, sin puntos).

        Es idempotente por día local y lleva el instante del hecho, por lo que reintentar es seguro.
        """
        settings = get_settings()
        svc_token, api_key = await aresolve_internal_auth(
            settings.INTERNAL_API_KEYS, SERVICE_NAME, legacy_token=settings.IA_ACTIVITIES_TOKEN
        )
        if not svc_token and not api_key:
            logger.warning("Evento de estudio omitido (actividad %s): sin credenciales internas", activity_id)
            return
        event = StudyEventContract(
            user_ref=user_ref, source="activity_completed", source_ref=activity_id, occurred_at=occurred_at
        )
        res = await cls._client().post_json(
            gamification_url(settings.GAMIFICATION_URL, "study_event"),
            event.model_dump(mode="json"),
            token=svc_token,
            api_key=api_key,
            default={},
            retries=2,
        )
        if not res.ok:
            logger.warning("Evento de estudio no registrado (actividad %s): %s", activity_id, res.error)

    @classmethod
    async def get_learning_summary(cls, token: str) -> ServiceResult[dict[str, Any]]:
        """Conteos de learning-paths (`/levels/me/summary`); no trae el árbol de cursos."""
        settings = get_settings()
        res = await cls._client().get_json(
            learning_paths_url(settings.LEVELS_URL, "summary_me"), token=token, default={}
        )
        data = res.data if isinstance(res.data, dict) else {}
        return ServiceResult(
            ok=res.ok,
            data=data,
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
