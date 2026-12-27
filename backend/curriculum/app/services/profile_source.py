"""Perfil y consentimientos del estudiante leídos de learner-profile (fuente de verdad).

El diseño y la recalibración de cursos usan el perfil que guarda learner-profile, no el que envía el
cliente: así nadie puede pedir un curso con un perfil inventado. Si el usuario no consintió el envío a
proveedores de IA externos, el curso se genera solo con modelos locales.
"""

import logging

from fastapi import HTTPException, status
from kronlearn_shared.contracts import LearnerProfile, profile_url
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.privacy import ConsentChecker
from kronlearn_shared.security import resolve_internal_api_key

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_http = InternalServiceClient(timeout_seconds=5.0)

CONSENTS = ConsentChecker(
    profile_base_url=lambda: get_settings().PROFILE_URL,
    api_key=lambda: resolve_internal_api_key(
        get_settings().INTERNAL_API_KEYS, "curriculum", legacy_token=get_settings().IA_CURRICULUM_TOKEN
    )
    or None,
)


async def fetch_learner_profile(token: str) -> LearnerProfile:
    """Perfil diagnosticado del usuario del token. 409 si no existe o falta el diagnóstico; 503 si no responde."""
    res = await _http.get_json(profile_url(get_settings().PROFILE_URL, "me"), token=token, default={})
    if res.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "profile_required", "message": "Completa tu perfil antes de diseñar un curso"},
        )
    if not res.ok:
        logger.warning("learner-profile no disponible al diseñar un curso (status=%s)", res.status_code)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No pudimos leer tu perfil en este momento. Intenta nuevamente.",
        )
    profile = LearnerProfile.model_validate(res.data)
    if profile.status != "diagnosed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "diagnostic_pending", "message": "Termina el diagnóstico de tu perfil para continuar"},
        )
    return profile


async def external_ai_allowed(user_ref: str) -> bool:
    return await CONSENTS.has(user_ref, "ai_external_processing")


async def aclose() -> None:
    await _http.aclose()
    await CONSENTS.aclose()
