"""Utilidades de observabilidad compartidas."""

from kronlearn_shared.observability.errors import install_error_handlers
from kronlearn_shared.observability.health import create_health_router
from kronlearn_shared.observability.logging import configure_json_logging
from kronlearn_shared.observability.metrics import (
    Counter,
    Histogram,
    MetricsRegistry,
    create_metrics_router,
)
from kronlearn_shared.observability.tracing import CorrelationIdMiddleware, get_trace_id

__all__ = [
    "Counter",
    "CorrelationIdMiddleware",
    "Histogram",
    "MetricsRegistry",
    "create_metrics_router",
    "configure_json_logging",
    "create_health_router",
    "get_trace_id",
    "install_error_handlers",
]
