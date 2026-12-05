"""Punto de entrada de KRONLEARN-COACHING-SERVICE."""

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

from app.api.v1.coaching import chat_router, coaching_router
from app.core.config import get_settings
from app.db.session import check_db_connection, get_db
from app.repositories.coaching_repo import CoachingRepository
from app.services.coaching_service import CONSENTS

settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await CONSENTS.aclose()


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
app.include_router(chat_router, prefix=settings.API_V1_PREFIX)
app.include_router(coaching_router, prefix=settings.API_V1_PREFIX)
app.include_router(
    create_internal_privacy_router(
        service="coaching",
        get_db=get_db,
        export_user_data=CoachingRepository.export_user_data,
        erase_user_data=CoachingRepository.erase_user_data,
        internal_keys_provider=lambda: get_settings().INTERNAL_API_KEYS,
    ),
    prefix=f"{settings.API_V1_PREFIX}/coaching",
)
