"""Cliente HTTP asíncrono compartido con pooling, trazabilidad y degradación explícita."""

import asyncio
from dataclasses import dataclass
import logging
from typing import Any, Generic, TypeVar

import httpx

from kronlearn_shared.observability import get_trace_id

logger = logging.getLogger(__name__)
T = TypeVar("T")

# Códigos transitorios: reintentar solo tiene sentido si la operación es idempotente.
RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
# Si el receptor pide esperar más que esto (Retry-After), no se reintenta: por ejemplo, un tope diario.
MAX_RETRY_AFTER_SECONDS = 30.0


def _parse_retry_after(value: str | None) -> float | None:
    """Retry-After en segundos (la forma de fecha HTTP no se usa entre servicios internos)."""
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


@dataclass(slots=True)
class ServiceResult(Generic[T]):
    """Resultado estructurado de una llamada a microservicio vecino."""

    ok: bool
    data: T
    status_code: int | None = None
    degraded: bool = False
    error: str | None = None
    retry_after: float | None = None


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
        retries: int = 0,
        backoff_seconds: float = 0.25,
    ) -> ServiceResult[T]:
        """POST con degradación explícita.

        ``retries`` > 0 reintenta ante errores de red y códigos transitorios (429, 502, 503, 504) con
        backoff exponencial. Úselo solo si el receptor es idempotente para esta petición (por ejemplo,
        porque el payload lleva ``idempotency_key``); de lo contrario un reintento puede duplicar efectos.
        """
        kwargs: dict[str, Any] = {"headers": self.build_headers(token=token, api_key=api_key)}
        if payload is not None:
            kwargs["json"] = payload
        return await self._send("POST", url, kwargs, default, retries=retries, backoff_seconds=backoff_seconds)

    async def delete_json(
        self,
        url: str,
        *,
        token: str | None = None,
        api_key: str | None = None,
        default: T,
        retries: int = 0,
        backoff_seconds: float = 0.25,
    ) -> ServiceResult[T]:
        """DELETE con degradación explícita (mismas reglas de reintento que ``post_json``)."""
        kwargs: dict[str, Any] = {"headers": self.build_headers(token=token, api_key=api_key)}
        return await self._send("DELETE", url, kwargs, default, retries=retries, backoff_seconds=backoff_seconds)

    async def _send(
        self,
        method: str,
        url: str,
        kwargs: dict[str, Any],
        default: T,
        *,
        retries: int,
        backoff_seconds: float,
    ) -> ServiceResult[T]:
        attempts = max(0, retries) + 1
        result: ServiceResult[T] = ServiceResult(ok=False, data=default, degraded=True, error="sin intentos")
        for attempt in range(1, attempts + 1):
            result = await self._send_once(method, url, kwargs, default)
            transient = result.status_code is None or result.status_code in RETRYABLE_STATUS_CODES
            long_wait = result.retry_after is not None and result.retry_after > MAX_RETRY_AFTER_SECONDS
            if result.ok or not transient or long_wait or attempt == attempts:
                return result
            delay = max(backoff_seconds * (2 ** (attempt - 1)), result.retry_after or 0.0)
            logger.info("Reintentando %s %s (intento %d/%d) en %.2fs", method, url, attempt + 1, attempts, delay)
            await asyncio.sleep(delay)
        return result

    async def _send_once(self, method: str, url: str, kwargs: dict[str, Any], default: T) -> ServiceResult[T]:
        try:
            # Método específico (post/delete) y no request(): conserva los puntos de extensión que usan las pruebas.
            resp = await getattr(self._get_client(), method.lower())(url, **kwargs)
            if resp.status_code in (200, 201, 202, 204):
                data = resp.json() if resp.content else default
                return ServiceResult(ok=True, data=data, status_code=resp.status_code, degraded=False)
            logger.warning("%s %s respondió HTTP %s: %s", method, url, resp.status_code, resp.text[:200])
            return ServiceResult(
                ok=False,
                data=default,
                status_code=resp.status_code,
                degraded=True,
                error=f"HTTP {resp.status_code}",
                retry_after=_parse_retry_after(resp.headers.get("Retry-After")),
            )
        except Exception as exc:
            logger.warning("Error enviando %s a %s: %s", method, url, exc)
            return ServiceResult(ok=False, data=default, status_code=None, degraded=True, error=str(exc))
