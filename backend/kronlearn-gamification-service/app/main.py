from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)
from sqlalchemy import text
from app.core.config import get_settings
from app.models.base_model import SessionLocal
from app.api.v1.routes import router as gamification_router


settings = get_settings()
configure_json_logging(settings.PROJECT_NAME)
app = FastAPI(title=settings.PROJECT_NAME)


def _check_db() -> bool:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return True
    finally:
        db.close()


cors_cfg = build_cors_config(settings.CORS_ALLOW_ORIGINS, allow_credentials=True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_cfg.allow_origins,
    allow_credentials=cors_cfg.allow_credentials,
    allow_methods=cors_cfg.allow_methods,
    allow_headers=cors_cfg.allow_headers,
)
app.add_middleware(CorrelationIdMiddleware)

app.include_router(create_health_router(settings.PROJECT_NAME, db_check_fn=_check_db))
app.include_router(gamification_router, prefix=f"{settings.API_V1_PREFIX}")
