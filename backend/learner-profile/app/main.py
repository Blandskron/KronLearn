"""Punto de entrada de kronlearn-learner-profile-service (perfilamiento y privacidad del ecosistema)."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
    create_metrics_router,
    install_error_handlers,
)

from app.api.v1.privacy import router as privacy_router
from app.api.v1.profile import router as profile_router
from app.core.config import get_settings
from app.core.metrics import REGISTRY
from app.db.session import check_db_connection
from app.services.privacy_orchestrator import PrivacyOrchestrator

SERVICE_VERSION = "3.0.0"

settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)

if not settings.INTERNAL_API_KEYS.strip():
    # En producción Settings ya falla al arrancar; en desarrollo se advierte.
    logging.getLogger(__name__).warning(
        "INTERNAL_API_KEYS vacío: la cascada ARCO y la verificación de consentimientos de otros servicios fallarán"
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await PrivacyOrchestrator.aclose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=SERVICE_VERSION,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)
install_error_handlers(app)

cors_cfg = build_cors_config(settings.CORS_ALLOW_ORIGINS, allow_credentials=True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_cfg.allow_origins,
    allow_credentials=cors_cfg.allow_credentials,
    allow_methods=cors_cfg.allow_methods,
    allow_headers=cors_cfg.allow_headers,
)
app.add_middleware(CorrelationIdMiddleware)

app.include_router(create_health_router(settings.PROJECT_NAME, version=SERVICE_VERSION, db_check_fn=check_db_connection))
app.include_router(create_metrics_router(REGISTRY, token_provider=lambda: get_settings().METRICS_TOKEN))
app.include_router(profile_router, prefix=settings.API_V1_PREFIX)
app.include_router(privacy_router, prefix=settings.API_V1_PREFIX)
