"""Contratos de learner-profile: resumen del perfil, consentimientos y registro de rutas.

- ``ProfileSummaryContract`` es la vista mínima para servicios que solo necesitan el tema y el nivel
  (activities, challenges): no incluye edad, perfil cognitivo ni estado emocional.
- ``ConsentPurpose`` es el catálogo cerrado de propósitos del aviso de privacidad. El registro, la
  verificación (``kronlearn_shared.privacy.consent``) y el frontend usan los mismos identificadores.
- ``PROFILE_ENDPOINTS`` registra las rutas de learner-profile que usan otros servicios; la suite del
  proveedor verifica que existen.
"""

from typing import Literal, get_args

from pydantic import Field

from kronlearn_shared.contracts.base import KronLearnBaseModel

PROFILE_CONTRACT_VERSION = "1.1.0"

ProfileStatusLiteral = Literal["draft", "diagnosed"]

ConsentPurpose = Literal["educational_profiling", "ai_external_processing", "affective_coaching"]
CONSENT_PURPOSES: tuple[str, ...] = get_args(ConsentPurpose)
# Sin este consentimiento no se puede crear el perfil (base: ejecución del servicio con aceptación expresa).
REQUIRED_CONSENT_PURPOSES: frozenset[str] = frozenset({"educational_profiling"})


class ProfileSummaryContract(KronLearnBaseModel):
    """Vista mínima del perfil para otros servicios (minimización de datos)."""

    schema_version: str = PROFILE_CONTRACT_VERSION
    user_ref: str
    target_topic: str
    language: str = "es"
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] = "beginner"
    pace: Literal["relaxed", "moderate", "intensive"] = "moderate"
    status: ProfileStatusLiteral = "diagnosed"


class ConsentStatusContract(KronLearnBaseModel):
    """Propósitos con consentimiento vigente para la versión actual del aviso."""

    schema_version: str = PROFILE_CONTRACT_VERSION
    user_ref: str
    policy_version: str
    granted: list[ConsentPurpose] = Field(default_factory=list)


PROFILE_ENDPOINTS: dict[str, tuple[str, str]] = {
    "me": ("GET", "/api/v1/profile/me"),
    "summary_me": ("GET", "/api/v1/profile/me/summary"),
    "consent_status": ("GET", "/api/v1/privacy/internal/consents/{user_ref}"),
}


def profile_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = PROFILE_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
