import os
from fastapi import FastAPI
from kronlearn_shared.observability import (
    CorrelationIdMiddleware,
    configure_json_logging,
    create_health_router,
)
from sqlalchemy import text

from app.core.config import get_settings
from app.core.cors import setup_cors
from app.core.database import SessionLocal
from app.core.openapi import setup_openapi
from app.api.routes.certificates import router as certificates_router


settings = get_settings()
configure_json_logging(settings.APP_NAME)


def _check_db() -> bool:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return True
    finally:
        db.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description="API para la emisión, verificación y descarga de certificados digitales",
        version="1.0.0",
    )

    # Configuración CORS y trazabilidad
    setup_cors(app)
    app.add_middleware(CorrelationIdMiddleware)

    # Inicializar DB al arrancar
    @app.on_event("startup")
    def on_startup():
        os.makedirs("./data", exist_ok=True)

    # Rutas
    app.include_router(create_health_router(settings.APP_NAME, version="1.0.0", db_check_fn=_check_db))
    app.include_router(certificates_router)

    # Healthcheck
    @app.get("/", tags=["health"])
    def health():
        return {"status": "ok", "service": settings.APP_NAME}

    # Configuración OpenAPI
    setup_openapi(app)

    return app


app = create_app()
