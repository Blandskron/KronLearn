"""Manejadores de error estándar: toda respuesta de error sigue el contrato ``ErrorResponse``.

Mantiene el campo ``detail`` con el mismo contenido que devolvía FastAPI, de modo que los clientes
existentes (frontend, otros servicios) siguen funcionando mientras migran a ``error_code``/``message``.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from kronlearn_shared.contracts.base import ErrorResponse
from kronlearn_shared.observability.tracing import get_trace_id

logger = logging.getLogger(__name__)


# Códigos estables del contrato (no dependen de los nombres de http.HTTPStatus, que cambian entre versiones).
_ERROR_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
    502: "bad_gateway",
    503: "service_unavailable",
    504: "gateway_timeout",
}


def _error_code_for(status_code: int) -> str:
    return _ERROR_CODES.get(status_code, f"http_{status_code}")


def _response(status_code: int, *, message: str, detail, headers: dict[str, str] | None = None) -> JSONResponse:
    body = ErrorResponse(
        error_code=_error_code_for(status_code),
        message=message,
        trace_id=get_trace_id(),
        detail=detail,
    )
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(body.model_dump(exclude_none=True)),
        headers=headers,
    )


def install_error_handlers(app: FastAPI) -> None:
    """Registra manejadores para HTTPException, errores de validación y excepciones no controladas."""

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else _error_code_for(exc.status_code)
        return _response(exc.status_code, message=message, detail=exc.detail, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return _response(422, message="La solicitud no cumple el contrato esperado", detail=exc.errors())

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado en %s %s", request.method, request.url.path)
        return _response(500, message="Error interno del servicio", detail="Error interno del servicio")
