"""Punto de entrada de KRONLEARN-CURRICULUM-SERVICE (Motor Curricular)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)

from app.api.v1.curriculum import router as curriculum_router
from app.api.v1.training import router as training_router
from app.core.config import get_settings
from app.db import session as db_session
from app.db.session import check_db_connection
from app.repositories.curriculum_repo import QuickTrainingRepository
from app.services import profile_source
from app.services.curriculum_service import CurriculumAIService

logger = logging.getLogger(__name__)
settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    db = db_session.SessionLocal()
    try:
        QuickTrainingRepository.ensure_default_seeded(db)
    except Exception as exc:
        logger.warning("Omitiendo seeding inicial de QuickTraining en arranque: %s", exc)
    finally:
        db.close()
    try:
        yield
    finally:
        await CurriculumAIService.aclose_http_client()
        await profile_source.aclose()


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
app.include_router(curriculum_router, prefix=settings.API_V1_PREFIX)
app.include_router(training_router, prefix=settings.API_V1_PREFIX)
