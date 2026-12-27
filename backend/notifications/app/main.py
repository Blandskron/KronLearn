"""Punto de entrada de KronLearn-Core-Notifications-Service."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
    create_metrics_router,
    install_error_handlers,
)
from kronlearn_shared.privacy import create_internal_privacy_router

from app.api.v1.notifications import router as notifications_router
from app.core import database
from app.core.config import get_settings
from app.core.cors import configure_cors
from app.core.metrics import REGISTRY
from app.repositories.privacy_repository import NotificationsPrivacyRepository

SERVICE_VERSION = "1.1.0"

settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    database.dispose_engine()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=SERVICE_VERSION,
    description=settings.DESCRIPTION,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)
install_error_handlers(app)
configure_cors(app)
app.add_middleware(CorrelationIdMiddleware)

app.include_router(
    create_health_router(
        settings.PROJECT_NAME,
        version=SERVICE_VERSION,
        # Lambda: se resuelve en cada llamada (las pruebas pueden sustituir la conexión).
        db_check_fn=lambda: database.check_db_connection(),
    )
)
app.include_router(create_metrics_router(REGISTRY, token_provider=lambda: get_settings().METRICS_TOKEN))
app.include_router(notifications_router, prefix=settings.API_PREFIX)
app.include_router(
    create_internal_privacy_router(
        service="notifications",
        get_db=database.get_db,
        export_user_data=NotificationsPrivacyRepository.export_user_data,
        erase_user_data=NotificationsPrivacyRepository.erase_user_data,
        # Solo INTERNAL_API_KEYS: ninguna otra credencial da acceso a datos personales.
        internal_keys_provider=lambda: get_settings().INTERNAL_API_KEYS,
    ),
    prefix=f"{settings.API_PREFIX}/notifications",
)
