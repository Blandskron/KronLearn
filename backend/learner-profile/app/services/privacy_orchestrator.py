"""Orquestación de derechos ARCO/DSAR hacia los servicios de dominio.

learner-profile es el punto de entrada de exportación y supresión: además de su propio perfil,
pide a cada servicio con datos del usuario su exportación y su borrado mediante endpoints internos
(X-API-KEY). Cada destino se ejecuta en paralelo y su resultado se informa por separado: un fallo
deja la solicitud como parcial y pendiente de reintento, nunca como completa.

Cubre todos los servicios con datos personales en ``kronlearn_db``. Los que usan
``kronlearn_shared.privacy.create_internal_privacy_router`` comparten rutas
(``/internal/privacy/export|erasure/{user_ref}``); gamification, challenges y certificates conservan
las suyas por compatibilidad.
"""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from kronlearn_shared.contracts import gamification_url, notifications_url
from kronlearn_shared.http import InternalServiceClient, ServiceResult
from kronlearn_shared.security import aresolve_internal_auth, resolve_internal_api_key

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

SERVICE_NAME = "profile"


@dataclass(frozen=True)
class PrivacyTarget:
    name: str
    erase_method: str  # "DELETE" o "POST", según el contrato existente del servicio
    erase_url: Callable[[Settings, str], str]
    export_url: Callable[[Settings, str], str] | None = None


def _ref(user_ref: str) -> str:
    return quote(user_ref, safe="")


TARGETS: tuple[PrivacyTarget, ...] = (
    PrivacyTarget(
        "gamification",
        "DELETE",
        lambda s, u: gamification_url(s.GAMIFICATION_URL, "privacy_erase", user_ref=_ref(u)),
        lambda s, u: gamification_url(s.GAMIFICATION_URL, "privacy_export", user_ref=_ref(u)),
    ),
    PrivacyTarget(
        "curriculum",
        "DELETE",
        lambda s, u: f"{s.CURRICULUM_URL}/api/v1/curriculum/internal/privacy/erasure/{_ref(u)}",
        lambda s, u: f"{s.CURRICULUM_URL}/api/v1/curriculum/internal/privacy/export/{_ref(u)}",
    ),
    PrivacyTarget(
        "evaluation",
        "DELETE",
        lambda s, u: f"{s.EVALUATION_URL}/api/v1/evaluation/internal/privacy/erasure/{_ref(u)}",
        lambda s, u: f"{s.EVALUATION_URL}/api/v1/evaluation/internal/privacy/export/{_ref(u)}",
    ),
    PrivacyTarget(
        "coaching",
        "DELETE",
        lambda s, u: f"{s.COACHING_URL}/api/v1/coaching/internal/privacy/erasure/{_ref(u)}",
        lambda s, u: f"{s.COACHING_URL}/api/v1/coaching/internal/privacy/export/{_ref(u)}",
    ),
    PrivacyTarget(
        "activities",
        "DELETE",
        lambda s, u: f"{s.ACTIVITIES_URL}/api/v1/activities/internal/privacy/erasure/{_ref(u)}",
        lambda s, u: f"{s.ACTIVITIES_URL}/api/v1/activities/internal/privacy/export/{_ref(u)}",
    ),
    PrivacyTarget(
        "learning-paths",
        "DELETE",
        lambda s, u: f"{s.LEARNING_PATHS_URL}/api/v1/levels/internal/privacy/erasure/{_ref(u)}",
        lambda s, u: f"{s.LEARNING_PATHS_URL}/api/v1/levels/internal/privacy/export/{_ref(u)}",
    ),
    PrivacyTarget(
        "notifications",
        "DELETE",
        lambda s, u: notifications_url(s.NOTIFICATIONS_URL, "privacy_erasure", user_ref=_ref(u)),
        lambda s, u: notifications_url(s.NOTIFICATIONS_URL, "privacy_export", user_ref=_ref(u)),
    ),
    PrivacyTarget(
        "challenges",
        "POST",
        lambda s, u: f"{s.CHALLENGES_URL}/api/v1/challenges/internal/erasure/{_ref(u)}",
    ),
    PrivacyTarget(
        "certificates",
        "POST",
        lambda s, u: f"{s.CERTIFICATES_URL}/api/v1/certificates/internal/erasure/{_ref(u)}",
    ),
)


@dataclass
class FanOutResult:
    ok: dict[str, Any]
    failed: dict[str, str]

    @property
    def complete(self) -> bool:
        return not self.failed


class PrivacyOrchestrator:
    _http: InternalServiceClient | None = None

    @classmethod
    def _client(cls) -> InternalServiceClient:
        if cls._http is None:
            cls._http = InternalServiceClient(timeout_seconds=get_settings().PRIVACY_HTTP_TIMEOUT_SECONDS)
        return cls._http

    @classmethod
    async def aclose(cls) -> None:
        if cls._http is not None:
            await cls._http.aclose()
            cls._http = None

    @staticmethod
    def _api_key(settings: Settings) -> str:
        return resolve_internal_api_key(settings.INTERNAL_API_KEYS, SERVICE_NAME)

    @classmethod
    async def _internal_auth(cls, settings: Settings) -> tuple[str | None, str | None]:
        return await aresolve_internal_auth(settings.INTERNAL_API_KEYS, SERVICE_NAME)

    @classmethod
    async def export_all(cls, user_ref: str) -> FanOutResult:
        settings = get_settings()
        svc_token, api_key = await cls._internal_auth(settings)
        targets = [t for t in TARGETS if t.export_url is not None]
        if not svc_token and not api_key:
            return FanOutResult(ok={}, failed={t.name: "sin credenciales internas" for t in targets})
        results = await asyncio.gather(
            *(
                cls._client().get_json(t.export_url(settings, user_ref), token=svc_token, api_key=api_key, default={})
                for t in targets
            )
        )
        return cls._collect(targets, results)

    @classmethod
    async def erase_all(cls, user_ref: str, only: set[str] | None = None) -> FanOutResult:
        """Pide la supresión a cada servicio (o solo a ``only`` en un reintento). Los borrados son
        idempotentes en los receptores, así que reintentar es seguro."""
        settings = get_settings()
        svc_token, api_key = await cls._internal_auth(settings)
        targets = [t for t in TARGETS if only is None or t.name in only]
        if not svc_token and not api_key:
            return FanOutResult(ok={}, failed={t.name: "sin credenciales internas" for t in targets})

        async def _erase(target: PrivacyTarget) -> ServiceResult:
            url = target.erase_url(settings, user_ref)
            if target.erase_method == "DELETE":
                return await cls._client().delete_json(url, token=svc_token, api_key=api_key, default={}, retries=1)
            return await cls._client().post_json(url, None, token=svc_token, api_key=api_key, default={}, retries=1)

        results = await asyncio.gather(*(_erase(t) for t in targets))
        return cls._collect(targets, results)

    @staticmethod
    def _collect(targets: list[PrivacyTarget], results: list[ServiceResult]) -> FanOutResult:
        ok: dict[str, Any] = {}
        failed: dict[str, str] = {}
        for target, result in zip(targets, results, strict=True):
            if result.ok:
                ok[target.name] = result.data
            else:
                failed[target.name] = result.error or "error desconocido"
                logger.warning("DSAR: %s no respondió correctamente (%s)", target.name, result.error)
        return FanOutResult(ok=ok, failed=failed)
