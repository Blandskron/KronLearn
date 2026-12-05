"""Rutas REST v1 del Motor de Perfilamiento: onboarding, diagnóstico, consulta y rectificación."""

from fastapi import APIRouter, Depends, Query, status
from kronlearn_shared.contracts import LearnerProfile, ProfileSummaryContract
from sqlalchemy.orm import Session

from app.core.rate_limit import limit_profile_init, limit_profile_writes
from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.profile import (
    DiagnosticAnswersRequest,
    DiagnosticStateOut,
    ProfileFeedbackResponse,
    ProfileInitRequest,
    ProfileInitResponse,
    ProfileUpdateRequest,
)
from app.services.profile_service import ProfileAIService

router = APIRouter(prefix="/profile", tags=["profile-profiling-engine"])


@router.post("/init", response_model=ProfileInitResponse, status_code=status.HTTP_201_CREATED)
async def init_profile(
    payload: ProfileInitRequest,
    restart: bool = Query(default=False, description="Reiniciar un perfil ya diagnosticado (se pierde el diagnóstico)"),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(limit_profile_init),
):
    """Crea el perfil (o lo reinicia) y genera los escenarios diagnósticos.

    403 `consent_required` sin consentimiento de perfilamiento; 403 `minimum_age` bajo la edad mínima;
    409 `profile_exists` si ya está diagnosticado y no se pide `restart`; 429 al superar el límite por hora.
    """
    return await ProfileAIService.init_profile(db, user.user_ref, payload, restart=restart)


@router.get("/me/diagnostic", response_model=DiagnosticStateOut)
def get_my_diagnostic(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Escenarios pendientes para retomar un diagnóstico interrumpido (vacío si ya está respondido)."""
    return ProfileAIService.diagnostic_state(db, user.user_ref)


@router.post("/answers", response_model=ProfileFeedbackResponse)
async def submit_diagnostic_answers(
    payload: DiagnosticAnswersRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(limit_profile_writes),
):
    """422 `incomplete_diagnostic` si no responde cada escenario una vez; 409 si ya estaba respondido."""
    return await ProfileAIService.submit_answers(db, user.user_ref, payload)


@router.get("/me", response_model=LearnerProfile)
def get_my_profile(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Perfil completo del estudiante (sin edad exacta). `status` indica si el diagnóstico está respondido."""
    return ProfileAIService.get_my_profile(db, user.user_ref)


@router.get("/me/summary", response_model=ProfileSummaryContract)
def get_my_profile_summary(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Vista mínima (tema, idioma, nivel, ritmo, estado) para servicios que no necesitan el perfil completo."""
    return ProfileAIService.get_summary(db, user.user_ref)


@router.patch("/me", response_model=LearnerProfile)
def rectify_my_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(limit_profile_writes),
):
    """Rectificación (ARCO): corrige datos sin repetir el diagnóstico."""
    return ProfileAIService.update_profile(db, user.user_ref, payload)
