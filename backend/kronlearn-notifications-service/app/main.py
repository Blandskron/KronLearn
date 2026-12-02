from fastapi import FastAPI
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)
from sqlalchemy import text
from app.core.config import settings
from app.core.cors import configure_cors
from app.core.database import SessionLocal
from app.api.v1.notifications import router as notifications_router

configure_json_logging(settings.PROJECT_NAME)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=settings.DESCRIPTION,
)


def _check_db() -> bool:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return True
    finally:
        db.close()


# Middleware CORS y trazabilidad
configure_cors(app)
app.add_middleware(CorrelationIdMiddleware)

# Routers
app.include_router(create_health_router(settings.PROJECT_NAME, version=settings.VERSION, db_check_fn=_check_db))
app.include_router(notifications_router, prefix=settings.API_PREFIX)
