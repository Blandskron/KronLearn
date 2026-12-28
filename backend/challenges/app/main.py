"""Punto de entrada de KRONLEARN-CHALLENGES-SERVICE."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)

from app.api.v1.challenges import router as challenges_router
from app.core.config import get_settings
from app.db.session import check_db_connection, engine
from app.services.challenge_service import ChallengeService


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await ChallengeService.aclose_http_client()
    engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_json_logging(settings.PROJECT_NAME)

    is_prod = settings.ENV.strip().lower() in ("prod", "production")
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )

    cors_cfg = build_cors_config(settings.CORS_ALLOW_ORIGINS, allow_credentials=True)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_cfg.allow_origins,
        allow_credentials=cors_cfg.allow_credentials,
        allow_methods=cors_cfg.allow_methods,
        allow_headers=cors_cfg.allow_headers,
    )
    application.add_middleware(CorrelationIdMiddleware)

    application.include_router(
        create_health_router(settings.PROJECT_NAME, version="2.0.0", db_check_fn=check_db_connection)
    )
    application.include_router(challenges_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
