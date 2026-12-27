from fastapi import APIRouter

from app.api.routes.certificates.routes_issue import router as issue_router
from app.api.routes.certificates.routes_verify import router as verify_router
from app.api.routes.certificates.routes_html import router as html_router
from app.api.routes.certificates.routes_download import router as download_router

router = APIRouter(prefix="/certificates", tags=["certificates"])

# Incluir cada subrouter
router.include_router(issue_router)
router.include_router(verify_router)
router.include_router(html_router)
router.include_router(download_router)
