"""Métricas de gamificación expuestas en ``GET /metrics`` (formato Prometheus).

Etiquetas de baja cardinalidad: servicio emisor, ``source``, resultado y endpoint; nunca el usuario.
"""

from kronlearn_shared.observability import MetricsRegistry

REGISTRY = MetricsRegistry()

AWARDS = REGISTRY.counter(
    "kronlearn_gamification_awards_total",
    "Movimientos de puntos recibidos por resultado: applied, duplicate, daily_cap o error.",
    ("issuer", "source", "outcome"),
)
POINTS_AWARDED = REGISTRY.counter(
    "kronlearn_gamification_points_awarded_total",
    "XP aplicados (delta_applied positivo) por servicio emisor y source.",
    ("issuer", "source"),
)
POINTS_DEDUCTED = REGISTRY.counter(
    "kronlearn_gamification_points_deducted_total",
    "XP descontados (valor absoluto de delta_applied negativo) por servicio emisor y source.",
    ("issuer", "source"),
)
RANKING_SECONDS = REGISTRY.histogram(
    "kronlearn_gamification_ranking_seconds",
    "Latencia de las consultas de ranking en el servicio (sin red), en segundos.",
    ("endpoint",),
)
RANKING_CACHE = REGISTRY.counter(
    "kronlearn_gamification_ranking_cache_total",
    "Consultas a la caché del ranking público por resultado: hit o miss.",
    ("result",),
)


def record_award(*, issuer: str, source: str, outcome: str, applied: int = 0) -> None:
    AWARDS.inc(issuer=issuer, source=source, outcome=outcome)
    if applied > 0:
        POINTS_AWARDED.inc(applied, issuer=issuer, source=source)
    elif applied < 0:
        POINTS_DEDUCTED.inc(-applied, issuer=issuer, source=source)
