"""Punto de entrada de kronlearn-learning-paths-service."""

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
from kronlearn_shared.privacy import create_internal_privacy_router

from app.api.v1.catalog import router as catalog_router
from app.api.v1.levels import router as levels_router
from app.core.config import get_settings
from app.core.metrics import REGISTRY
from app.db.session import check_db_connection, get_db
from app.repositories.privacy_repo import LearningPathsPrivacyRepository
from app.services.common import http_client
from app.services.question_generation import generation_client

SERVICE_VERSION = "3.1.0"

settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)

if not settings.INTERNAL_API_KEYS.strip():
    logging.getLogger(__name__).warning(
        "INTERNAL_API_KEYS vacío: no se otorgan puntos ni certificados ni se sincroniza con activities"
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await http_client.aclose()
    await generation_client.aclose()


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
# El catálogo va antes: sus rutas fijas (/levels/catalog/...) no deben confundirse con las de nivel.
app.include_router(catalog_router, prefix=settings.API_V1_PREFIX)
app.include_router(levels_router, prefix=settings.API_V1_PREFIX)
app.include_router(
    create_internal_privacy_router(
        service="learning-paths",
        get_db=get_db,
        export_user_data=LearningPathsPrivacyRepository.export_user_data,
        erase_user_data=LearningPathsPrivacyRepository.erase_user_data,
        internal_keys_provider=lambda: get_settings().INTERNAL_API_KEYS,
    ),
    prefix=f"{settings.API_V1_PREFIX}/levels",
)
