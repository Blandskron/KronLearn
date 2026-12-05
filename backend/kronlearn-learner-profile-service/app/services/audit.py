"""Auditoría de privacidad: qué se hizo y sobre qué recurso, con el actor seudonimizado (sin PII en claro)."""

import logging

from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.security import pseudonymize_ref
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.profile_repo import AuditRepository

logger = logging.getLogger(__name__)


def audit(db: Session, *, actor_ref: str, action: str, resource_type: str) -> None:
    """Agrega el registro a la transacción en curso (se confirma con la operación auditada)."""
    actor_hash = pseudonymize_ref(actor_ref, get_settings().PII_PSEUDONYM_SALT or None)
    AuditRepository.add(db, actor_ref_hash=actor_hash, action=action, resource_type=resource_type, trace_id=get_trace_id())
    logger.info("privacy.audit action=%s resource=%s actor=%s", action, resource_type, actor_hash)
