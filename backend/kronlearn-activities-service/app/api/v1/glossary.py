"""Rutas REST v1 para Glosario Universal (con alias /glosario por compatibilidad)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.activity import CompetenciaTreeOut, GlossaryTermCreate, GlossaryWordOut
from app.services.activity_service import GlossaryService

router = APIRouter(tags=["glossary"])


@router.post("/glossary/", response_model=GlossaryWordOut, status_code=status.HTTP_201_CREATED)
def create_glossary_term(
    payload: GlossaryTermCreate,
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return GlossaryService.add_term(db, payload)


@router.get("/glossary/tree", response_model=list[CompetenciaTreeOut])
@router.get("/glosario/tree", response_model=list[CompetenciaTreeOut])
def get_glossary_tree(db: Session = Depends(get_db), _user: AuthUser = Depends(get_current_user)):
    return GlossaryService.get_tree(db)


@router.get("/glossary/{topic}", response_model=CompetenciaTreeOut)
@router.get("/glosario/{topic}", response_model=CompetenciaTreeOut)
def get_glossary_by_topic(topic: str, db: Session = Depends(get_db), _user: AuthUser = Depends(get_current_user)):
    return GlossaryService.get_by_topic(db, topic)
