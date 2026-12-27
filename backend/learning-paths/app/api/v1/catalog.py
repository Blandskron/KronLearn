"""Rutas del catálogo de instructores (auditoría learning-paths, Ciclo 5).

Bajo ``/levels/catalog`` para reutilizar el proxy de learning-paths sin tocar nginx:

- Estudiantes: ``GET /levels/catalog`` y ``POST /levels/catalog/{id}/enroll``.
- Autores (``AUTHORING_ROLES``): ``/levels/catalog/authoring`` (borrador, publicar, archivar, borrar si nunca se
  publicó) y ``/levels/catalog/reviews`` (aprobar o rechazar certificados de sus cursos).
"""

from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.levels import tree_of
from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.catalog import (
    CatalogAuthoringOut,
    CatalogAuthoringSummaryOut,
    CatalogCourseDraftIn,
    CatalogPublicOut,
    CertificateReviewOut,
    ReviewDecisionIn,
)
from app.schemas.level import CourseTreeOut
from app.services.catalog import CatalogAuthoringService, CatalogEnrollmentService, CertificateReviewService

router = APIRouter(prefix="/levels/catalog", tags=["catalog"])


# ── Estudiantes ──────────────────────────────────────────────────────────────────────────────────────────
@router.get("", response_model=list[CatalogPublicOut])
def list_catalog(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Cursos publicados (versión vigente, sin preguntas) y si el estudiante ya está inscrito."""
    return CatalogEnrollmentService.list_published(db, user.user_ref)


@router.post(
    "/{catalog_id}/enroll",
    response_model=CourseTreeOut,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "Ya estaba inscrito (idempotente)"}, 409: {"description": "No disponible"}},
)
async def enroll(
    catalog_id: str, response: Response, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)
):
    course_id, created = await CatalogEnrollmentService.enroll(db, user.user_ref, catalog_id)
    if not created:
        response.status_code = status.HTTP_200_OK
    return tree_of(db, user.user_ref, course_id)


# ── Autores ──────────────────────────────────────────────────────────────────────────────────────────────
@router.get("/authoring", response_model=list[CatalogAuthoringSummaryOut])
def list_authoring(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return CatalogAuthoringService.list_owned(db, user)


@router.post("/authoring", response_model=CatalogAuthoringOut, status_code=status.HTTP_201_CREATED)
def create_draft(payload: CatalogCourseDraftIn, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return CatalogAuthoringService.to_out(db, CatalogAuthoringService.create(db, user, payload))


@router.get("/authoring/{catalog_id}", response_model=CatalogAuthoringOut)
def get_draft(catalog_id: str, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return CatalogAuthoringService.to_out(db, CatalogAuthoringService.get(db, user, catalog_id))


@router.put("/authoring/{catalog_id}", response_model=CatalogAuthoringOut)
def update_draft(
    catalog_id: str,
    payload: CatalogCourseDraftIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CatalogAuthoringService.to_out(db, CatalogAuthoringService.update(db, user, catalog_id, payload))


@router.delete("/authoring/{catalog_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_draft(catalog_id: str, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    CatalogAuthoringService.delete(db, user, catalog_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/authoring/{catalog_id}/publish", response_model=CatalogAuthoringOut)
def publish(catalog_id: str, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return CatalogAuthoringService.to_out(db, CatalogAuthoringService.publish(db, user, catalog_id))


@router.post("/authoring/{catalog_id}/archive", response_model=CatalogAuthoringOut)
def archive(catalog_id: str, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return CatalogAuthoringService.to_out(db, CatalogAuthoringService.archive(db, user, catalog_id))


@router.get("/reviews", response_model=list[CertificateReviewOut])
def list_reviews(
    review_status: Literal["pending", "approved", "rejected"] | None = Query(default="pending", alias="status"),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CertificateReviewService.list_reviews(db, user, review_status)


@router.post("/reviews/{review_id}/approve", response_model=CertificateReviewOut)
async def approve_review(
    review_id: str,
    payload: ReviewDecisionIn,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await CertificateReviewService.approve(db, user, review_id, payload.note, background=background)


@router.post("/reviews/{review_id}/reject", response_model=CertificateReviewOut)
async def reject_review(
    review_id: str,
    payload: ReviewDecisionIn,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await CertificateReviewService.reject(db, user, review_id, payload.note, background=background)
