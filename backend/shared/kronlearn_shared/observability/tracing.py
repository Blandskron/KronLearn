"""Propagación de X-Trace-ID / X-Correlation-ID entre microservicios."""

from contextvars import ContextVar
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

TRACE_ID_HEADER = "X-Trace-ID"
_trace_id_ctx: ContextVar[str | None] = ContextVar("kronlearn_trace_id", default=None)


def get_trace_id() -> str | None:
    """Obtiene el trace_id activo en el contexto actual."""
    return _trace_id_ctx.get()


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Extrae o genera X-Trace-ID por petición y lo propaga en la respuesta."""

    async def dispatch(self, request: Request, call_next) -> Response:
        trace_id = request.headers.get(TRACE_ID_HEADER) or request.headers.get("X-Correlation-ID") or str(uuid4())
        token = _trace_id_ctx.set(trace_id)
        try:
            response = await call_next(request)
            response.headers[TRACE_ID_HEADER] = trace_id
            return response
        finally:
            _trace_id_ctx.reset(token)
