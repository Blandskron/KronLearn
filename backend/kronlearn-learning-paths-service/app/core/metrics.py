"""Métricas de learning-paths en `GET /metrics` (Prometheus). Nunca se etiqueta por usuario ni por curso."""

from kronlearn_shared.observability import MetricsRegistry

REGISTRY = MetricsRegistry()

COURSES_CREATED = REGISTRY.counter(
    "kronlearn_learning_paths_courses_created_total", "Cursos creados por origen (blueprint, authoring o catalog).", ("source",)
)
LEVEL_ATTEMPTS = REGISTRY.counter(
    "kronlearn_learning_paths_level_attempts_total", "Intentos de nivel corregidos, por resultado.", ("result",)
)
ATTEMPT_COOLDOWNS = REGISTRY.counter(
    "kronlearn_learning_paths_attempt_cooldowns_total", "Intentos rechazados por enfriamiento (429).", ()
)
CERTIFICATES = REGISTRY.counter(
    "kronlearn_learning_paths_certificates_total",
    "Cursos completados que pidieron certificado, por resultado (issued, policy_unmet, issuer_failed).",
    ("outcome",),
)
LEVEL_APPROVALS = REGISTRY.counter(
    "kronlearn_learning_paths_level_approvals_total", "Niveles aprobados por revisión pedagógica, por servicio.", ("service",)
)
QUESTION_REGENERATIONS = REGISTRY.counter(
    "kronlearn_learning_paths_question_regenerations_total",
    "Niveles de respaldo cuyas preguntas se regeneraron, por nuevo origen (llm o mixed).",
    ("outcome",),
)
CATALOG_PUBLICATIONS = REGISTRY.counter(
    "kronlearn_learning_paths_catalog_publications_total",
    "Cambios de estado de cursos de catálogo (published, republished, archived).",
    ("action",),
)
CATALOG_ENROLLMENTS = REGISTRY.counter(
    "kronlearn_learning_paths_catalog_enrollments_total", "Inscripciones nuevas a cursos de catálogo.", ()
)
CERTIFICATE_REVIEWS = REGISTRY.counter(
    "kronlearn_learning_paths_certificate_reviews_total",
    "Revisiones de certificado de cursos de catálogo (requested, approved, rejected).",
    ("outcome",),
)
LEVEL_QUESTIONS = REGISTRY.counter(
    "kronlearn_learning_paths_level_questions_total",
    "Niveles materializados según el origen de sus preguntas (llm, mixed, template).",
    ("source",),
)
ACTIVITY_SYNCS = REGISTRY.counter(
    "kronlearn_learning_paths_activity_syncs_total", "Sincronizaciones de actividades con activities, por resultado.", ("outcome",)
)
