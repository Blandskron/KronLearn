"""Métricas de learner-profile en `GET /metrics` (Prometheus). Nunca se etiqueta por usuario."""

from kronlearn_shared.observability import MetricsRegistry

REGISTRY = MetricsRegistry()

PROFILES_STARTED = REGISTRY.counter(
    "kronlearn_profile_started_total",
    "Perfiles iniciados o reiniciados, por modo de IA del diagnóstico (external o local).",
    ("llm_mode", "restart"),
)
PROFILES_DIAGNOSED = REGISTRY.counter(
    "kronlearn_profile_diagnosed_total", "Diagnósticos completados (fin del onboarding).", ()
)
PROFILES_RECTIFIED = REGISTRY.counter(
    "kronlearn_profile_rectified_total", "Rectificaciones de perfil (PATCH /profile/me).", ()
)
CONSENT_CHANGES = REGISTRY.counter(
    "kronlearn_profile_consent_changes_total", "Consentimientos otorgados o revocados.", ("purpose", "action")
)
DSAR_REQUESTS = REGISTRY.counter(
    "kronlearn_profile_dsar_requests_total", "Solicitudes ARCO por tipo y resultado.", ("request_type", "status")
)
