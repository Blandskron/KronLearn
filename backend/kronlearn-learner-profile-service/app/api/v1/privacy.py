"""Endpoints de Aviso de Privacidad y Registro de Consentimiento (ISO/IEC 29184 & TS 27560)."""

import hashlib
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from kronlearn_shared.security import APIKeyValidator
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.models.profile import ConsentRecord, DSARRequestRecord, LearnerProfileRecord, OutboxEventRecord
from app.services.privacy_orchestrator import PrivacyOrchestrator

logger = logging.getLogger(__name__)

ERASURE_EVENT = "privacy.user_erasure_requested"

router = APIRouter(prefix="/privacy", tags=["privacy-compliance"])

POLICY_VERSION = "2026.12.1"


class ConsentGrantRequest(BaseModel):
    purpose: str = Field(..., min_length=3, max_length=64)
    policy_version: str = Field(default=POLICY_VERSION, max_length=32)
    legal_basis: str = Field(default="consent", max_length=64)


class ConsentRevokeRequest(BaseModel):
    purpose: str = Field(..., min_length=3, max_length=64)


class ConsentRecordOut(BaseModel):
    id: str
    purpose: str
    policy_version: str
    legal_basis: str
    status: str
    evidence_hash: str | None
    granted_at: datetime
    revoked_at: datetime | None


@router.get("/notice")
def get_privacy_notice() -> dict:
    """Devuelve el aviso de privacidad versionado conforme a ISO/IEC 29184."""
    return {
        "policy_version": POLICY_VERSION,
        "controller": "KronLearn Open Source Deployment",
        "purposes": [
            {
                "id": "educational_profiling",
                "title": "Perfilamiento cognitivo y personalización de rutas",
                "legal_basis": "contract_or_consent",
                "required": True,
            },
            {
                "id": "ai_external_processing",
                "title": "Procesamiento por proveedores LLM externos (con redacción PII)",
                "legal_basis": "consent",
                "required": False,
            },
            {
                "id": "affective_coaching",
                "title": "Acompañamiento conversacional y detección de fatiga",
                "legal_basis": "explicit_consent",
                "required": False,
            },
        ],
        "rights": ["access", "rectification", "erasure", "opposition", "portability", "restriction"],
    }


@router.post("/consents", response_model=ConsentRecordOut, status_code=status.HTTP_201_CREATED)
def grant_consent(
    payload: ConsentGrantRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    raw_evidence = f"{user.user_ref}:{payload.purpose}:{payload.policy_version}:{now.isoformat()}"
    evidence_hash = hashlib.sha256(raw_evidence.encode("utf-8")).hexdigest()

    record = ConsentRecord(
        user_ref=user.user_ref,
        purpose=payload.purpose,
        policy_version=payload.policy_version,
        legal_basis=payload.legal_basis,
        status="granted",
        evidence_hash=evidence_hash,
        granted_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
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


@router.get("/consents", response_model=list[ConsentRecordOut])
def list_consents(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    rows = db.scalars(
        select(ConsentRecord)
        .where(ConsentRecord.user_ref == user.user_ref)
        .order_by(ConsentRecord.granted_at.desc())
    ).all()
    return [
        ConsentRecordOut(
            id=r.id,
            purpose=r.purpose,
            policy_version=r.policy_version,
            legal_basis=r.legal_basis,
            status=r.status,
            evidence_hash=r.evidence_hash,
            granted_at=r.granted_at,
            revoked_at=r.revoked_at,
        )
        for r in rows
    ]


@router.post("/consents/revoke", response_model=ConsentRecordOut)
def revoke_consent(
    payload: ConsentRevokeRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    active_records = db.scalars(
        select(ConsentRecord)
        .where(
            ConsentRecord.user_ref == user.user_ref,
            ConsentRecord.purpose == payload.purpose,
            ConsentRecord.status == "granted",
        )
        .order_by(ConsentRecord.granted_at.desc())
    ).all()
    if not active_records:
        raise HTTPException(status_code=404, detail="No active consent found for purpose")

    now = datetime.now(timezone.utc)
    for rec in active_records:
        rec.status = "revoked"
        rec.revoked_at = now
    db.commit()
    record = active_records[0]
    db.refresh(record)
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


@router.get("/export")
async def export_my_data(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Portabilidad ARCO/ARCOP: exporta perfil, consentimientos y los datos de cada servicio de dominio.

    Los servicios que no respondan figuran en ``unavailable_services`` y la solicitud queda ``partial``.
    """
    services = await PrivacyOrchestrator.export_all(user.user_ref)
    now = datetime.now(timezone.utc)
    profile = db.scalar(select(LearnerProfileRecord).where(LearnerProfileRecord.user_ref == user.user_ref))
    consents = db.scalars(
        select(ConsentRecord).where(ConsentRecord.user_ref == user.user_ref)
    ).all()

    dsar = DSARRequestRecord(
        user_ref=user.user_ref,
        request_type="export",
        status="completed" if services.complete else "partial",
        requested_at=now,
        completed_at=now if services.complete else None,
    )
    db.add(dsar)
    db.commit()

    return {
        "dsar_id": dsar.id,
        "exported_at": now.isoformat(),
        "user_ref": user.user_ref,
        "profile": {
            "id": profile.id,
            "full_name": profile.full_name,
            "country": profile.country,
            "age": profile.age,
            "age_band": profile.age_band,
            "target_topic": profile.target_topic,
            "prior_knowledge_level": profile.prior_knowledge_level,
            "pace": profile.pace,
            "profile_payload": profile.profile_payload,
            "scenarios": [
                {
                    "id": s.id,
                    "title": s.title,
                    "selected_option": s.selected_option,
                }
                for s in profile.scenarios
            ],
        }
        if profile
        else None,
        "consents": [
            {
                "id": c.id,
                "purpose": c.purpose,
                "policy_version": c.policy_version,
                "status": c.status,
                "granted_at": c.granted_at.isoformat(),
                "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None,
            }
            for c in consents
        ],
        "services": services.ok,
        "unavailable_services": sorted(services.failed),
    }


@router.get("/dsar")
def list_dsar_requests(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> list[dict]:
    rows = db.scalars(
        select(DSARRequestRecord)
        .where(DSARRequestRecord.user_ref == user.user_ref)
        .order_by(DSARRequestRecord.requested_at.desc())
    ).all()
    return [
        {
            "id": r.id,
            "request_type": r.request_type,
            "status": r.status,
            "requested_at": r.requested_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        }
        for r in rows
    ]


@router.delete("/me")
async def delete_my_profile_and_request_erasure(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Derecho de Supresión: elimina perfil y escenarios, revoca consentimientos y propaga el borrado.

    Pide la supresión a cada servicio de dominio. Si alguno falla, la solicitud queda ``partial`` y el
    evento outbox queda ``pending`` con los servicios faltantes, para reintentarlo con
    ``POST /privacy/internal/erasure/retry`` aunque la cuenta ya no exista.
    """
    services = await PrivacyOrchestrator.erase_all(user.user_ref)
    now = datetime.now(timezone.utc)
    profile = db.scalar(select(LearnerProfileRecord).where(LearnerProfileRecord.user_ref == user.user_ref))
    deleted_profile = False
    if profile:
        db.delete(profile)
        deleted_profile = True

    active_consents = db.scalars(
        select(ConsentRecord).where(
            ConsentRecord.user_ref == user.user_ref,
            ConsentRecord.status == "granted",
        )
    ).all()
    for c in active_consents:
        c.status = "revoked"
        c.revoked_at = now

    dsar = DSARRequestRecord(
        user_ref=user.user_ref,
        request_type="delete",
        status="completed" if services.complete else "partial",
        requested_at=now,
        completed_at=now if services.complete else None,
    )
    db.add(dsar)
    db.flush()
    db.add(
        OutboxEventRecord(
            event_type=ERASURE_EVENT,
            aggregate_id=user.user_ref,
            payload={
                "user_ref": user.user_ref,
                "dsar_id": dsar.id,
                "requested_at": now.isoformat(),
                "pending_services": sorted(services.failed),
            },
            status="processed" if services.complete else "pending",
        )
    )
    db.commit()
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
    x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
) -> dict:
    """Reintenta supresiones parciales (X-API-KEY; para un job programado u operación manual).

    Solo vuelve a llamar a los servicios que quedaron pendientes. Cuando todos responden, la solicitud
    DSAR pasa a ``completed`` y el evento a ``processed``.
    """
    APIKeyValidator(get_settings().INTERNAL_API_KEYS).verify_service(x_api_key)
    events = db.scalars(
        select(OutboxEventRecord)
        .where(OutboxEventRecord.event_type == ERASURE_EVENT, OutboxEventRecord.status == "pending")
        .order_by(OutboxEventRecord.created_at)
        .limit(limit)
    ).all()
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
        completed += 1
    db.commit()
    if still_pending:
        logger.warning("DSAR: %d supresiones siguen pendientes tras el reintento", still_pending)
    return {"processed": len(events), "completed": completed, "still_pending": still_pending}
