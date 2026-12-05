"""Punto de entrada del servicio unificado KRONLEARN-ACTIVITIES-SERVICE."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.privacy import create_internal_privacy_router
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)

from app.api.v1.activities import router as activities_router
from app.api.v1.glossary import router as glossary_router
from app.core.config import get_settings
from app.db.session import check_db_connection, get_db
from app.repositories.privacy_repo import ActivitiesPrivacyRepository
from app.services.clients import ServiceClients

settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await ServiceClients.aclose()


app = FastAPI(title=settings.PROJECT_NAME, version="2.0.0", lifespan=lifespan)

cors_cfg = build_cors_config(settings.CORS_ALLOW_ORIGINS, allow_credentials=True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_cfg.allow_origins,
    allow_credentials=cors_cfg.allow_credentials,
    allow_methods=cors_cfg.allow_methods,
    allow_headers=cors_cfg.allow_headers,
)
app.add_middleware(CorrelationIdMiddleware)

app.include_router(create_health_router(settings.PROJECT_NAME, version="2.0.0", db_check_fn=check_db_connection))
app.include_router(activities_router, prefix=settings.API_V1_PREFIX)
app.include_router(glossary_router, prefix=settings.API_V1_PREFIX)
app.include_router(
    create_internal_privacy_router(
        service="activities",
        get_db=get_db,
        export_user_data=ActivitiesPrivacyRepository.export_user_data,
        erase_user_data=ActivitiesPrivacyRepository.erase_user_data,
        internal_keys_provider=lambda: get_settings().INTERNAL_API_KEYS,
    ),
    prefix=f"{settings.API_V1_PREFIX}/activities",
)
