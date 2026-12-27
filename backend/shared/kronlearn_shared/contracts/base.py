"""Modelos base y respuestas estándar de la plataforma."""

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    """Retorna timestamp UTC con zona horaria."""
    return datetime.now(timezone.utc)


class KronLearnBaseModel(BaseModel):
    """Modelo base Pydantic v2 con configuración estricta y soporte ORM."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ErrorResponse(KronLearnBaseModel):
    """Contrato estándar de error HTTP entre microservicios."""

    error_code: str = Field(..., description="Código de error legible por máquina")
    message: str = Field(..., description="Mensaje descriptivo del error")
    trace_id: str | None = Field(default=None, description="ID de trazabilidad de la petición")
    details: dict[str, Any] | None = Field(default=None)
    detail: Any = Field(
        default=None,
        description="Compatibilidad: mismo contenido que devolvía FastAPI en 'detail' antes de adoptar este contrato",
    )


class HealthResponse(KronLearnBaseModel):
    """Contrato estándar para GET /health."""

    status: Literal["ok"] = "ok"
    service: str
    version: str = "0.1.0"


class ReadyResponse(KronLearnBaseModel):
    """Contrato estándar para GET /ready."""

    status: Literal["ready", "not_ready"]
    service: str
    checks: dict[str, str] = Field(default_factory=dict)
