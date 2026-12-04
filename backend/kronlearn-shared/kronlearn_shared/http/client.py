"""Cliente HTTP asíncrono compartido con pooling, trazabilidad y degradación explícita."""

from dataclasses import dataclass
import logging
from typing import Any, Generic, TypeVar

import httpx

from kronlearn_shared.observability import get_trace_id

logger = logging.getLogger(__name__)
T = TypeVar("T")


@dataclass(slots=True)
class ServiceResult(Generic[T]):
    """Resultado estructurado de una llamada a microservicio vecino."""

    ok: bool
    data: T
    status_code: int | None = None
    degraded: bool = False
    error: str | None = None


class InternalServiceClient:
    """Encapsula llamadas HTTP asíncronas con pooling y propagación de Bearer, X-API-KEY y X-Trace-ID."""

    def __init__(self, timeout_seconds: float = 8.0) -> None:
        self._timeout_seconds = timeout_seconds
        self._client: httpx.AsyncClient | None = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self._timeout_seconds,
                limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
        self._client = None

    @staticmethod
    def build_headers(token: str | None = None, api_key: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if api_key:
            headers["X-API-KEY"] = api_key
        trace_id = get_trace_id()
        if trace_id:
            headers["X-Trace-ID"] = trace_id
        return headers

    async def get_json(
        self,
        url: str,
        *,
        token: str | None = None,
        api_key: str | None = None,
        default: T,
    ) -> ServiceResult[T]:
        try:
            resp = await self._get_client().get(url, headers=self.build_headers(token=token, api_key=api_key))
            if resp.status_code == 200:
                return ServiceResult(ok=True, data=resp.json(), status_code=200, degraded=False)
            logger.warning("GET %s respondió HTTP %s", url, resp.status_code)
            return ServiceResult(
                ok=False,
                data=default,
                status_code=resp.status_code,
                degraded=True,
                error=f"HTTP {resp.status_code}",
            )
        except Exception as exc:
            logger.warning("Error consultando %s: %s", url, exc)
            return ServiceResult(ok=False, data=default, status_code=None, degraded=True, error=str(exc))

    async def post_json(
        self,
        url: str,
        payload: dict[str, Any] | None = None,
        *,
        token: str | None = None,
        api_key: str | None = None,
        default: T,
    ) -> ServiceResult[T]:
        try:
            kwargs: dict[str, Any] = {"headers": self.build_headers(token=token, api_key=api_key)}
            if payload is not None:
                kwargs["json"] = payload
            resp = await self._get_client().post(url, **kwargs)
            if resp.status_code in (200, 201, 202):
                data = resp.json() if resp.content else default
                return ServiceResult(ok=True, data=data, status_code=resp.status_code, degraded=False)
            logger.warning("POST %s respondió HTTP %s: %s", url, resp.status_code, resp.text[:200])
            return ServiceResult(
                ok=False,
                data=default,
                status_code=resp.status_code,
                degraded=True,
                error=f"HTTP {resp.status_code}",
            )
        except Exception as exc:
            logger.warning("Error enviando POST a %s: %s", url, exc)
            return ServiceResult(ok=False, data=default, status_code=None, degraded=True, error=str(exc))
