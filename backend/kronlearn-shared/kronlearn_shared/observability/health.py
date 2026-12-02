"""Router estándar /health y /ready para microservicios FastAPI."""

import logging
from typing import Callable

from fastapi import APIRouter, HTTPException, status

from kronlearn_shared.contracts.base import HealthResponse, ReadyResponse

logger = logging.getLogger(__name__)


def create_health_router(
    service_name: str,
    version: str = "0.1.0",
    db_check_fn: Callable[[], bool] | None = None,
) -> APIRouter:
    """Crea un APIRouter con endpoints /health y /ready."""
    router = APIRouter(tags=["Observability"])

    @router.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service=service_name, version=version)

    @router.get("/ready", response_model=ReadyResponse)
    def ready() -> ReadyResponse:
        if db_check_fn is None:
            return ReadyResponse(status="ready", service=service_name, checks={"database": "not_configured"})
        try:
            ok = db_check_fn()
        except Exception as exc:
            logger.warning("Readiness check failed for %s: %s", service_name, exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"status": "not_ready", "service": service_name, "checks": {"database": "unavailable"}},
            ) from exc
        if not ok:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"status": "not_ready", "service": service_name, "checks": {"database": "down"}},
            )
        return ReadyResponse(status="ready", service=service_name, checks={"database": "up"})

    return router
