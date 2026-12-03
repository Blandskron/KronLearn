from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from app.core.config import get_settings

settings = get_settings()


def setup_openapi(app: FastAPI):
    """Configura el esquema OpenAPI con JWT Bearer."""
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        openapi_schema = get_openapi(
            title=settings.APP_NAME,
            version="1.0.0",
            description="Servicio de certificados digitales",
            routes=app.routes,
        )
        openapi_schema["components"]["securitySchemes"] = {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        }
        public_paths = {
            "/",
            "/health",
            "/ready",
            "/.well-known/jwks.json",
            "/certificates/{code}",
            "/certificates/{code}/html",
            "/certificates/{code}/download",
            "/certificates/{code}/integrity",
            "/certificates/{code}/credential",
            "/api/v1/certificates/{code}",
            "/api/v1/certificates/{code}/html",
            "/api/v1/certificates/{code}/download",
            "/api/v1/certificates/{code}/integrity",
            "/api/v1/certificates/{code}/credential",
        }
        for path, methods in openapi_schema["paths"].items():
            for method in methods.values():
                if path not in public_paths:
                    method["security"] = [{"bearerAuth": []}]
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi
