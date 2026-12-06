"""Rutas REST v1 para Motor de Evaluación (Evaluación y Seguimiento)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from kronlearn_shared.contracts import QuestionGenerationRequestContract, QuestionGenerationResultContract
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import AuthUser, get_current_user, require_service, verify_internal_api_key
from app.db.session import get_db
from app.repositories.evaluation_repo import EvaluationRepository
from app.schemas.evaluation import (
    AppealOut,
    AppealResolveRequest,
    EvaluateRubricRequest,
    EvaluationAndAdaptationSignal,
    PeerReviewOut,
)
from app.services.ai_evaluator import EvaluationAIService

router = APIRouter(prefix="/evaluation", tags=["evaluation-engine"])


@router.post(
    "/evaluate-rubric",
    response_model=EvaluationAndAdaptationSignal,
    response_model_exclude={"adaptations": {"__all__": {"target_agent"}}},
    status_code=status.HTTP_201_CREATED,
)
@router.post(
    "/evaluate",
    response_model=EvaluationAndAdaptationSignal,
    response_model_exclude={"adaptations": {"__all__": {"target_agent"}}},
    status_code=status.HTTP_201_CREATED,
)
async def evaluate_submission(
    payload: EvaluateRubricRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await EvaluationAIService.evaluate_and_persist(db, user.user_ref, payload)


@router.post("/internal/questions/generate", response_model=QuestionGenerationResultContract)
async def generate_level_questions(
    payload: QuestionGenerationRequestContract,
    _caller: str = Depends(require_service(lambda: get_settings().question_generation_services)),
):
    """Preguntas de un nivel para learning-paths (servicio ``levels``); no recibe datos del estudiante."""
    return await EvaluationAIService.generate_questions(payload)


@router.get(
    "/evaluations/me",
    response_model=list[EvaluationAndAdaptationSignal],
    response_model_exclude={"__all__": {"adaptations": {"__all__": {"target_agent"}}}},
)
def list_my_evaluations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    rows = EvaluationRepository.list_user_evaluations(db, user.user_ref, limit=limit, offset=offset)
    return [EvaluationAndAdaptationSignal.model_validate(r.signal_payload) for r in rows]


@router.get(
    "/evaluations/{evaluation_id}",
    response_model=EvaluationAndAdaptationSignal,
    response_model_exclude={"adaptations": {"__all__": {"target_agent"}}},
)
def get_evaluation_detail(
    evaluation_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    row = EvaluationRepository.get_evaluation_by_id(db, evaluation_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluación no encontrada")
    if row.user_ref != user.user_ref and not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para ver esta evaluación")
    return EvaluationAndAdaptationSignal.model_validate(row.signal_payload)


class HumanReviewAppealRequest(BaseModel):
    evaluation_id: str = Field(..., min_length=1, max_length=64)
    reason: str = Field(..., min_length=5, max_length=1000)


@router.get("/ai-transparency")
def get_ai_transparency_notice() -> dict:
    """Divulgación de sistema IA conforme al EU AI Act Art. 50 y GDPR Art. 22."""
    return {
        "ai_generated": True,
        "disclosure": "Las evaluaciones formativas y retroalimentación son generadas por sistemas de IA.",
        "human_review_available": True,
        "appeal_endpoint": "/api/v1/evaluation/appeal",
    }


@router.post("/appeal", status_code=status.HTTP_202_ACCEPTED)
def request_human_review(
    payload: HumanReviewAppealRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Permite solicitar revisión humana sobre una evaluación automatizada (GDPR Art. 22)."""
    existing = EvaluationRepository.get_evaluation_by_id(db, payload.evaluation_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluación no encontrada")
    if existing.user_ref != user.user_ref:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para apelar esta evaluación")
    appeal = EvaluationRepository.save_appeal(db, user.user_ref, payload.evaluation_id, payload.reason)
    return {
        "appeal_id": appeal.id,
        "status": appeal.status,
        "evaluation_id": appeal.evaluation_id,
        "user_ref": appeal.user_ref,
        "reason": appeal.reason,
    }


@router.get("/appeals", response_model=list[AppealOut])
def list_appeals(
    status_filter: str | None = Query(default=None, alias="status"),
    user_ref: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Lista apelaciones humanas (estudiantes ven las propias; revisores pueden auditar toda la cola)."""
    is_reviewer = user.has_any_role({"admin", "instructor", "reviewer"})
    effective_user = user_ref if is_reviewer else user.user_ref
    return EvaluationRepository.list_appeals(
        db, user_ref=effective_user, status=status_filter, limit=limit, offset=offset
    )


@router.patch("/appeals/{appeal_id}", response_model=AppealOut)
def resolve_appeal(
    appeal_id: str,
    payload: AppealResolveRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Resuelve una solicitud de revisión humana (solo admin, instructor o reviewer)."""
    if not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores, instructores o revisores pueden resolver apelaciones",
        )
    resolved = EvaluationRepository.resolve_appeal(
        db,
        appeal_id,
        reviewer_ref=user.user_ref,
        status=payload.status,
        resolution_note=payload.resolution_note,
    )
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Apelación no encontrada")
    return resolved


class PeerReviewRequest(BaseModel):
    evaluation_id: str = Field(..., min_length=1, max_length=64)
    clarity_score: float = Field(..., ge=0.0, le=100.0)
    depth_score: float = Field(..., ge=0.0, le=100.0)
    feedback: str = Field(..., min_length=5, max_length=2000)


@router.get("/analytics/competencies")
def get_competency_analytics(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Radar real de competencias y alerta temprana de retención basada en evaluaciones persistidas."""
    rows = EvaluationRepository.list_all_user_evaluations(db, user.user_ref)
    if not rows:
        return {
            "evaluations_count": 0,
            "average_score": 0.0,
            "retention_risk": "unknown",
            "competencies": [],
        }

    totals: dict[str, list[float]] = {}
    for r in rows:
        for cs in (r.signal_payload or {}).get("criterion_scores", []):
            if isinstance(cs, dict) and cs.get("criterion_name"):
                totals.setdefault(str(cs["criterion_name"]), []).append(float(cs.get("score", 0.0)))

    competencies = [
        {"name": name, "average_score": round(sum(vals) / len(vals), 2), "samples": len(vals)}
        for name, vals in totals.items()
    ]
    avg = round(sum(r.overall_score for r in rows) / len(rows), 2)
    risk = "low" if avg >= 75 else ("medium" if avg >= 55 else "high")
    return {
        "evaluations_count": len(rows),
        "average_score": avg,
        "retention_risk": risk,
        "competencies": competencies,
    }


@router.post("/peer-review", status_code=status.HTTP_201_CREATED)
def submit_peer_review(
    payload: PeerReviewRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Registra y persiste una revisión entre pares guiada por rúbrica."""
    existing = EvaluationRepository.get_evaluation_by_id(db, payload.evaluation_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluación no encontrada")
    if existing.user_ref == user.user_ref:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes enviar una revisión entre pares sobre tu propia evaluación",
        )
    overall = round((payload.clarity_score + payload.depth_score) / 2.0, 2)
    saved = EvaluationRepository.save_peer_review(
        db=db,
        evaluation_id=payload.evaluation_id,
        reviewer_ref=user.user_ref,
        clarity_score=payload.clarity_score,
        depth_score=payload.depth_score,
        overall_score=overall,
        feedback=payload.feedback,
    )
    return {
        "peer_review_id": saved.id,
        "status": "recorded",
        "reviewer_ref": saved.reviewer_ref,
        "evaluation_id": saved.evaluation_id,
        "overall_score": saved.overall_score,
        "feedback": saved.feedback,
    }


@router.get("/peer-reviews", response_model=list[PeerReviewOut])
def list_peer_reviews(
    evaluation_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Lista revisiones entre pares (por evaluación o emitidas por el usuario)."""
    if evaluation_id:
        return EvaluationRepository.list_peer_reviews(db, evaluation_id=evaluation_id, limit=limit, offset=offset)
    return EvaluationRepository.list_peer_reviews(db, reviewer_ref=user.user_ref, limit=limit, offset=offset)


@router.get("/internal/privacy/export/{user_ref}")
def export_user_evaluation_data(
    user_ref: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(verify_internal_api_key),
):
    """Exportación DSAR interna (X-API-KEY) de evaluaciones, apelaciones, peer reviews y respuestas de foro."""
    return EvaluationRepository.export_user_data(db, user_ref)


@router.delete("/internal/privacy/erasure/{user_ref}")
def erase_user_evaluation_data(
    user_ref: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(verify_internal_api_key),
):
    """Supresión DSAR interna (X-API-KEY) de datos personales del motor de evaluación."""
    return EvaluationRepository.erase_user_data(db, user_ref)
