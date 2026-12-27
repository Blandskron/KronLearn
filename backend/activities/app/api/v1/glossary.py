"""Rutas REST v1 para Glosario Universal (con alias /glosario por compatibilidad)."""

from fastapi import APIRouter, Depends, Query, status
from kronlearn_shared.contracts import GlossaryBatchSyncIn
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, require_internal_or_admin
from app.db.session import get_db
from app.schemas.activity import (
    CompetenciaTreeOut,
    FlashcardOut,
    FlashcardReviewIn,
    GlossaryBatchSyncOut,
    GlossaryTermCreate,
    GlossaryWordOut,
)
from app.services.activity_service import GlossaryService

router = APIRouter(tags=["glossary"])


@router.get("/glossary/flashcards/due", response_model=list[FlashcardOut])
@router.get("/glosario/flashcards/due", response_model=list[FlashcardOut])
def list_flashcards_for_review(
    due_only: bool = Query(default=False),
    topic: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return GlossaryService.list_flashcards(db, user.user_ref, due_only=due_only, topic=topic, limit=limit)


@router.post("/glossary/flashcards/{term_id}/review", response_model=FlashcardOut)
@router.post("/glosario/flashcards/{term_id}/review", response_model=FlashcardOut)
def submit_flashcard_review(
    term_id: str,
    payload: FlashcardReviewIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return GlossaryService.review_flashcard(db, user.user_ref, term_id, payload.quality)


@router.post("/glossary/batch", response_model=GlossaryBatchSyncOut, status_code=status.HTTP_201_CREATED)
def sync_glossary_batch(
    payload: GlossaryBatchSyncIn,
    db: Session = Depends(get_db),
    _actor: AuthUser = Depends(require_internal_or_admin),
):
    return GlossaryService.sync_terms_batch(db, payload)


@router.post("/glossary/", response_model=GlossaryWordOut, status_code=status.HTTP_201_CREATED)
def create_glossary_term(
    payload: GlossaryTermCreate,
    db: Session = Depends(get_db),
    _actor: AuthUser = Depends(require_internal_or_admin),
):
    return GlossaryService.add_term(db, payload)


@router.get("/glossary/tree", response_model=list[CompetenciaTreeOut])
@router.get("/glosario/tree", response_model=list[CompetenciaTreeOut])
def get_glossary_tree(
    search: str | None = Query(default=None),
    course_id: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return GlossaryService.get_tree(db, search=search, course_id=course_id, limit=limit, offset=offset)


@router.get("/glossary/{topic}", response_model=CompetenciaTreeOut)
@router.get("/glosario/{topic}", response_model=CompetenciaTreeOut)
def get_glossary_by_topic(topic: str, db: Session = Depends(get_db), _user: AuthUser = Depends(get_current_user)):
    return GlossaryService.get_by_topic(db, topic)
