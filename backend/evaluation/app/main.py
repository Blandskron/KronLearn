"""Punto de entrada de KRONLEARN-EVALUATION-SERVICE (Motor de Evaluación)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)

from app.api.v1.forum import router as forum_router
from app.api.v1.evaluation import router as evaluation_router
from app.core.config import get_settings
from app.db.session import check_db_connection
from app.services.ai_evaluator import CONSENTS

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
app.include_router(evaluation_router, prefix=settings.API_V1_PREFIX)
app.include_router(forum_router, prefix=settings.API_V1_PREFIX)
# Alias legacy oculto de OpenAPI para compatibilidad hacia atrás
app.include_router(forum_router, include_in_schema=False)
