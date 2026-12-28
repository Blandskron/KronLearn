"""Métricas de notificaciones expuestas en ``GET /metrics`` (formato Prometheus).

Etiquetas de baja cardinalidad: servicio emisor, tipo de aviso y resultado; nunca el usuario.
"""

from kronlearn_shared.observability import MetricsRegistry

REGISTRY = MetricsRegistry()

SENT = REGISTRY.counter(
    "kronlearn_notifications_sent_total",
    "Avisos recibidos en /send por resultado: created, duplicate o forbidden.",
    ("issuer", "type", "outcome"),
)
MARKED_READ = REGISTRY.counter(
    "kronlearn_notifications_marked_read_total",
    "Avisos marcados como leídos por modo: one o all.",
    ("mode",),
)
