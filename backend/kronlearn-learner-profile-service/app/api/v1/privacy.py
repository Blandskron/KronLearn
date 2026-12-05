"""Aviso de privacidad, consentimientos y derechos ARCO (acceso, portabilidad y supresión en cascada)."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Path, Query, Response, status
from kronlearn_shared.contracts import ConsentPurpose, ConsentStatusContract
from kronlearn_shared.observability import get_trace_id
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import DSAR_REQUESTS
from app.core.rate_limit import limit_export, limit_profile_writes
from app.core.security import AuthUser, get_current_user, require_service
from app.db.session import get_db
from app.models.profile import DSARRequestRecord
from app.repositories.profile_repo import ConsentRepository, DSARRepository, OutboxRepository, ProfileRepository
from app.services.audit import audit
from app.services.consent_service import ConsentService, notice
from app.services.privacy_orchestrator import PrivacyOrchestrator
from app.services.profile_service import ProfileAIService

logger = logging.getLogger(__name__)

ERASURE_EVENT = "privacy.user_erasure_requested"

router = APIRouter(prefix="/privacy", tags=["privacy-compliance"])


class ConsentGrantRequest(BaseModel):
    purpose: ConsentPurpose
    policy_version: str = Field(..., max_length=32, description="Versión del aviso que el usuario leyó")


class ConsentRevokeRequest(BaseModel):
    purpose: ConsentPurpose


class ConsentRecordOut(BaseModel):
    id: str
    purpose: str
    policy_version: str
    legal_basis: str
    status: str
    evidence_hash: str | None
    granted_at: datetime
    revoked_at: datetime | None


def _consent_out(record) -> ConsentRecordOut:
    return ConsentRecordOut(
        id=record.id,
        purpose=record.purpose,
        policy_version=record.policy_version,
        legal_basis=record.legal_basis,
        status=record.status,
        evidence_hash=record.evidence_hash,
        granted_at=record.granted_at,
        revoked_at=record.revoked_at,
    )


@router.get("/notice")
def get_privacy_notice() -> dict:
    """Aviso de privacidad vigente (versión, responsable, propósitos y derechos)."""
    return notice()


@router.post("/consents", response_model=ConsentRecordOut, status_code=status.HTTP_201_CREATED)
def grant_consent(
    payload: ConsentGrantRequest,
    response: Response,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(limit_profile_writes),
):
    """201 si se registra; 200 si ya estaba vigente (idempotente); 409 `policy_outdated` con un aviso viejo."""
    record, created = ConsentService.grant(db, user.user_ref, payload.purpose, payload.policy_version)
    if not created:
        response.status_code = status.HTTP_200_OK
    return _consent_out(record)


@router.get("/consents", response_model=list[ConsentRecordOut])
def list_consents(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return [_consent_out(r) for r in ConsentRepository.history(db, user.user_ref)]


@router.get("/consents/status", response_model=ConsentStatusContract)
def my_consent_status(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Propósitos vigentes para la versión actual del aviso (lo que la interfaz muestra como activado)."""
    return ConsentService.status(db, user.user_ref)


@router.post("/consents/revoke", response_model=ConsentRecordOut)
def revoke_consent(
    payload: ConsentRevokeRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(limit_profile_writes),
):
    """Los demás servicios dejan de tratar ese propósito en cuanto vence su caché (60 s)."""
    return _consent_out(ConsentService.revoke(db, user.user_ref, payload.purpose))


@router.get("/internal/consents/{user_ref}", response_model=ConsentStatusContract)
def consent_status_for_service(
    user_ref: str = Path(..., min_length=1, max_length=128),
    db: Session = Depends(get_db),
    _caller: str = Depends(require_service(lambda: get_settings().consent_status_services)),
):
    """Para `kronlearn_shared.privacy.ConsentChecker` (solo servicios autorizados)."""
    return ConsentService.status(db, user_ref)


@router.get("/export")
async def export_my_data(db: Session = Depends(get_db), user: AuthUser = Depends(limit_export)) -> dict:
    """Portabilidad: perfil (descifrado), consentimientos, solicitudes ARCO y una sección por servicio.
    Los servicios que no respondan figuran en ``unavailable_services`` y la solicitud queda ``partial``.
    """
    services = await PrivacyOrchestrator.export_all(user.user_ref)
    now = datetime.now(timezone.utc)
    record = ProfileRepository.get_by_user_ref(db, user.user_ref)
    status_value = "completed" if services.complete else "partial"
    dsar = DSARRequestRecord(
        user_ref=user.user_ref,
        request_type="export",
        status=status_value,
        requested_at=now,
        completed_at=now if services.complete else None,
    )
    db.add(dsar)
    audit(db, actor_ref=user.user_ref, action="dsar.export", resource_type="user_data")
    db.commit()
    DSAR_REQUESTS.inc(request_type="export", status=status_value)
    return {
        "dsar_id": dsar.id,
        "exported_at": now.isoformat(),
        "user_ref": user.user_ref,
        "profile": ProfileAIService.personal_data(record) if record else None,
        "consents": [_consent_out(c).model_dump(mode="json") for c in ConsentRepository.history(db, user.user_ref)],
        "dsar_requests": [_dsar_out(r) for r in DSARRepository.for_user(db, user.user_ref)],
        "services": services.ok,
        "unavailable_services": sorted(services.failed),
    }


def _dsar_out(r: DSARRequestRecord) -> dict:
    return {
        "id": r.id,
        "request_type": r.request_type,
        "status": r.status,
        "requested_at": r.requested_at.isoformat(),
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
    }


@router.get("/dsar")
def list_dsar_requests(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> list[dict]:
    return [_dsar_out(r) for r in DSARRepository.for_user(db, user.user_ref)]


@router.delete("/me")
async def delete_my_profile_and_request_erasure(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Supresión: borra perfil, escenarios y eventos con datos del usuario, revoca consentimientos y propaga
    el borrado a cada servicio. Si alguno falla, la solicitud queda ``partial`` y el evento ``pending`` con los
    servicios faltantes, para reintentarlo con ``POST /privacy/internal/erasure/retry``.
    """
    services = await PrivacyOrchestrator.erase_all(user.user_ref)
    now = datetime.now(timezone.utc)
    deleted_profile = ProfileRepository.delete_for_user(db, user.user_ref)
    OutboxRepository.delete_user_payloads(db, user.user_ref)
    ConsentService.revoke_all(db, user.user_ref)
    status_value = "completed" if services.complete else "partial"
    dsar = DSARRequestRecord(
        user_ref=user.user_ref,
        request_type="delete",
        status=status_value,
        requested_at=now,
        completed_at=now if services.complete else None,
    )
    db.add(dsar)
    db.flush()
    OutboxRepository.add(
        db,
        event_type=ERASURE_EVENT,
        aggregate_id=user.user_ref,
        payload={
            "user_ref": user.user_ref,
            "dsar_id": dsar.id,
            "requested_at": now.isoformat(),
            "pending_services": sorted(services.failed),
        },
        status="processed" if services.complete else "pending",
        trace_id=get_trace_id(),
    )
    audit(db, actor_ref=user.user_ref, action="dsar.erasure", resource_type="user_data")
    db.commit()
    DSAR_REQUESTS.inc(request_type="delete", status=status_value)
    return {
        "status": "erased" if services.complete else "partial",
        "dsar_id": dsar.id,
        "deleted_profile": deleted_profile,
        "services": {**{name: "erased" for name in services.ok}, **{name: "pending" for name in services.failed}},
        "outbox_event": ERASURE_EVENT,
    }


@router.post("/internal/erasure/retry")
async def retry_pending_erasures(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
    _caller: str = Depends(require_service(lambda: get_settings().erasure_retry_services)),
) -> dict:
    """Reintenta supresiones parciales (job programado u operación manual, solo servicios autorizados).
    Solo vuelve a llamar a los servicios pendientes; cuando todos responden, la solicitud pasa a
    ``completed`` y el evento a ``processed``.
    """
    events = OutboxRepository.pending(db, event_type=ERASURE_EVENT, limit=limit)
    completed = still_pending = 0
    for event in events:
        pending = set(event.payload.get("pending_services") or [])
        result = await PrivacyOrchestrator.erase_all(event.aggregate_id, only=pending or None)
        remaining = sorted(result.failed)
        event.payload = {**event.payload, "pending_services": remaining}
        if remaining:
            still_pending += 1
            continue
        event.status = "processed"
        dsar = db.get(DSARRequestRecord, event.payload.get("dsar_id"))
        if dsar:
            dsar.status = "completed"
            dsar.completed_at = datetime.now(timezone.utc)
            DSAR_REQUESTS.inc(request_type="delete", status="completed")
        completed += 1
    db.commit()
    if still_pending:
        logger.warning("DSAR: %d supresiones siguen pendientes tras el reintento", still_pending)
    return {"processed": len(events), "completed": completed, "still_pending": still_pending}
