from fastapi import FastAPI
from app.core.config import settings
from app.core.cors import configure_cors
from app.api.v1.notifications import router as notifications_router
from app.api.health import router as health_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=settings.DESCRIPTION,
)

# Middleware CORS
configure_cors(app)

# Routers
app.include_router(health_router, prefix="")
app.include_router(notifications_router, prefix=settings.API_PREFIX)
