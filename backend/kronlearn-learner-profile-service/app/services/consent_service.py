"""Aviso de privacidad y consentimientos por propósito (ISO/IEC 29184, ISO/IEC TS 27560).

El catálogo de propósitos es el de ``kronlearn_shared.contracts.ConsentPurpose``: el aviso, el registro y la
verificación en otros servicios usan los mismos identificadores. Un consentimiento vale para la versión del
aviso con la que se otorgó; si el aviso cambia de versión, hay que volver a pedirlo.
"""

import hashlib
import json
from datetime import datetime, timezone

from kronlearn_shared.contracts import CONSENT_PURPOSES, REQUIRED_CONSENT_PURPOSES, ConsentStatusContract
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import problem
from app.core.metrics import CONSENT_CHANGES
from app.models.profile import ConsentRecord
from app.repositories.profile_repo import ConsentRepository
from app.services.audit import audit

POLICY_VERSION = "2026.12.2"

_PURPOSES = {
    "educational_profiling": {
        "title": "Perfilamiento educativo",
        "description": (
            "Usamos tu tema, nivel, ritmo y las respuestas del diagnóstico para personalizar tus cursos. "
            "Sin esto no podemos crear tu ruta de aprendizaje."
        ),
        "legal_basis": "consent",
    },
    "ai_external_processing": {
        "title": "Procesamiento con proveedores de IA externos",
        "description": (
            "Enviamos tu tema y tus objetivos, sin datos que te identifiquen, a proveedores de IA externos "
            "para generar el diagnóstico y el contenido. Si no lo aceptas, usamos solo modelos locales."
        ),
        "legal_basis": "consent",
    },
    "affective_coaching": {
        "title": "Acompañamiento emocional",
        "description": (
            "El coach detecta señales de estrés o frustración en lo que escribes para adaptar el tono y sugerir "
            "pausas. Si no lo aceptas, el coach responde sin registrar tu estado emocional."
        ),
        "legal_basis": "explicit_consent",
    },
}
assert set(_PURPOSES) == set(CONSENT_PURPOSES), "El aviso debe cubrir exactamente los propósitos del contrato"  # noqa: S101


def notice() -> dict:
    settings = get_settings()
    return {
        "policy_version": POLICY_VERSION,
        "controller": settings.PRIVACY_CONTROLLER_NAME,
        "contact_email": settings.PRIVACY_CONTACT_EMAIL or None,
        "purposes": [
            {"id": pid, **meta, "required": pid in REQUIRED_CONSENT_PURPOSES} for pid, meta in _PURPOSES.items()
        ],
        "rights": ["access", "rectification", "erasure", "opposition", "portability", "restriction"],
    }


def _notice_hash() -> str:
    return hashlib.sha256(json.dumps(_PURPOSES, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _validate_purpose(purpose: str) -> None:
    if purpose not in CONSENT_PURPOSES:
        raise problem(422, "unknown_purpose", f"Propósito desconocido: {purpose}")


class ConsentService:
    @staticmethod
    def active_purposes(db: Session, user_ref: str) -> set[str]:
        return {c.purpose for c in ConsentRepository.active(db, user_ref, policy_version=POLICY_VERSION)}

    @classmethod
    def has(cls, db: Session, user_ref: str, purpose: str) -> bool:
        return purpose in cls.active_purposes(db, user_ref)

    @classmethod
    def status(cls, db: Session, user_ref: str) -> ConsentStatusContract:
        granted = sorted(cls.active_purposes(db, user_ref))
        return ConsentStatusContract(user_ref=user_ref, policy_version=POLICY_VERSION, granted=granted)

    @staticmethod
    def grant(db: Session, user_ref: str, purpose: str, policy_version: str) -> tuple[ConsentRecord, bool]:
        """Devuelve (registro, creado). Repetir el mismo consentimiento vigente no crea duplicados."""
        _validate_purpose(purpose)
        if policy_version != POLICY_VERSION:
            raise problem(
                409, "policy_outdated", f"El aviso vigente es la versión {POLICY_VERSION}; vuelve a leerlo"
            )
        current = [c for c in ConsentRepository.active(db, user_ref, policy_version=POLICY_VERSION) if c.purpose == purpose]
        if current:
            return current[0], False
        now = datetime.now(timezone.utc)
        evidence = f"{user_ref}:{purpose}:{POLICY_VERSION}:{_notice_hash()}:{now.isoformat()}"
        record = ConsentRecord(
            user_ref=user_ref,
            purpose=purpose,
            policy_version=POLICY_VERSION,
            legal_basis=_PURPOSES[purpose]["legal_basis"],
            status="granted",
            evidence_hash=hashlib.sha256(evidence.encode("utf-8")).hexdigest(),
            granted_at=now,
        )
        db.add(record)
        audit(db, actor_ref=user_ref, action="consent.granted", resource_type=f"consent:{purpose}")
        db.commit()
        db.refresh(record)
        CONSENT_CHANGES.inc(purpose=purpose, action="granted")
        return record, True

    @staticmethod
    def revoke(db: Session, user_ref: str, purpose: str) -> ConsentRecord:
        _validate_purpose(purpose)
        active = [c for c in ConsentRepository.active(db, user_ref) if c.purpose == purpose]
        if not active:
            raise problem(404, "consent_not_found", "No tienes un consentimiento vigente para ese propósito")
        now = datetime.now(timezone.utc)
        for record in active:
            record.status = "revoked"
            record.revoked_at = now
        audit(db, actor_ref=user_ref, action="consent.revoked", resource_type=f"consent:{purpose}")
        db.commit()
        db.refresh(active[0])
        CONSENT_CHANGES.inc(purpose=purpose, action="revoked")
        return active[0]

    @staticmethod
    def revoke_all(db: Session, user_ref: str) -> None:
        """Usado por la supresión: no confirma (lo hace la transacción de la supresión)."""
        now = datetime.now(timezone.utc)
        for record in ConsentRepository.active(db, user_ref):
            record.status = "revoked"
            record.revoked_at = now
