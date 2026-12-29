"""Verificación de consentimientos contra learner-profile, con caché corta y fallo cerrado.

Los servicios que tratan datos según un propósito del aviso (perfilamiento, envío a LLM externos,
coaching afectivo) preguntan aquí antes de hacerlo::

    CONSENTS = ConsentChecker(
        profile_base_url=lambda: settings.PROFILE_URL,
        api_key=lambda: resolve_internal_api_key(settings.INTERNAL_API_KEYS, "coaching"),
    )
    if await CONSENTS.has(user_ref, "affective_coaching"):
        ...

- **Caché:** ``ttl_seconds`` (60 por defecto): una revocación tarda como máximo eso en propagarse.
- **Fallo cerrado:** si learner-profile no responde o no hay clave, se asume que no hay consentimiento
  (se registra una advertencia). Nunca se trata un dato sin poder demostrar la base.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from threading import Lock
from urllib.parse import quote

from kronlearn_shared.contracts.profile import CONSENT_PURPOSES, ConsentStatusContract, profile_url
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security.kroniam import ServiceTokenProvider

logger = logging.getLogger("kronlearn.privacy.consent")


class ConsentChecker:
    def __init__(
        self,
        *,
        profile_base_url: Callable[[], str],
        api_key: Callable[[], str | None],
        token_provider: ServiceTokenProvider | Callable[[], str | None] | None = None,
        ttl_seconds: float = 60.0,
        timeout_seconds: float = 3.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._base_url = profile_base_url
        self._api_key = api_key
        self._token_provider = token_provider if token_provider is not None else ServiceTokenProvider.from_env()
        self._ttl = ttl_seconds
        self._clock = clock
        self._client = InternalServiceClient(timeout_seconds=timeout_seconds)
        self._cache: dict[str, tuple[float, frozenset[str]]] = {}
        self._lock = Lock()

    async def _resolve_credentials(self) -> tuple[str | None, str | None]:
        if isinstance(self._token_provider, ServiceTokenProvider):
            if self._token_provider.is_configured():
                token = await self._token_provider.aget_token()
                if token:
                    return token, None
        elif callable(self._token_provider):
            token = self._token_provider()
            if token:
                return token, None
        key = self._api_key()
        return None, (key or None)

    async def granted(self, user_ref: str) -> frozenset[str]:
        now = self._clock()
        with self._lock:
            hit = self._cache.get(user_ref)
        if hit and now - hit[0] < self._ttl:
            return hit[1]

        token, key = await self._resolve_credentials()
        if not token and not key:
            logger.warning("Consentimiento no verificable: sin credenciales internas; se asume sin consentimiento")
            return frozenset()
        url = profile_url(self._base_url(), "consent_status", user_ref=quote(user_ref, safe=""))
        res = await self._client.get_json(url, token=token, api_key=key, default={})
        if not res.ok:
            logger.warning("Consentimiento no verificable (status=%s); se asume sin consentimiento", res.status_code)
            return frozenset()
        status = ConsentStatusContract.model_validate(res.data)
        purposes = frozenset(p for p in status.granted if p in CONSENT_PURPOSES)
        with self._lock:
            self._cache[user_ref] = (now, purposes)
        return purposes

    async def has(self, user_ref: str, purpose: str) -> bool:
        if purpose not in CONSENT_PURPOSES:
            raise ValueError(f"Propósito desconocido: {purpose}")
        return purpose in await self.granted(user_ref)

    def invalidate(self, user_ref: str | None = None) -> None:
        with self._lock:
            if user_ref is None:
                self._cache.clear()
            else:
                self._cache.pop(user_ref, None)

    async def aclose(self) -> None:
        await self._client.aclose()
