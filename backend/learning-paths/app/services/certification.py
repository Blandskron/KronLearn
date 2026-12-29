"""Emisión del certificado en certificates (idempotente por curso y estudiante)."""

import logging

from kronlearn_shared.contracts import CertificateCreateContract

from app.core.config import get_settings
from app.models.level import Course
from app.services.common import http_client, internal_auth

logger = logging.getLogger(__name__)


async def issue_certificate(
    user_ref: str, student_name: str, course: Course, evaluation_score: float, *, token: str | None = None
) -> str | None:
    """Pide el certificado a certificates; None si falla.

    Con ``token`` viaja el JWT del estudiante (emisión al completar); sin él, solo la identidad ``levels:``
    (emisión tras la revisión de un instructor, que no actúa en nombre del estudiante).
    """
    settings = get_settings()
    score = round(float(evaluation_score), 2)
    payload = CertificateCreateContract(
        user_ref=user_ref,
        student_name=(student_name or user_ref)[:255],
        course_name=course.title[:255],
        discipline=course.topic[:128],
        course_id=course.id,
        certificate_type="achievement" if score >= 70.0 else "completion",
        evaluation_score=score,
        idempotency_key=f"course:{course.id}:user:{user_ref}",
    )
    svc_token, api_key = await internal_auth(settings)
    res = await http_client.post_json(
        f"{settings.CERTIFICATES_URL.rstrip('/')}/certificates/",
        payload=payload.model_dump(mode="json", exclude_none=True),
        token=svc_token or token,
        api_key=api_key,
        default={},
        retries=2,
    )
    code = res.data.get("certificate_code") if res.ok and isinstance(res.data, dict) else None
    if not code:
        logger.warning("Emisión de certificado falló (status=%s, error=%s)", res.status_code, res.error)
    return code
