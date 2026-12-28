"""Métricas en formato de texto de Prometheus, sin dependencias externas.

Contadores e histogramas con etiquetas, seguros entre hilos, y un router ``GET /metrics``. Los valores
son por proceso (cada réplica expone los suyos; Prometheus los suma). Las etiquetas deben tener baja
cardinalidad: servicio emisor, ``source`` o resultado, nunca ``user_ref``.

Ejemplo::

    REGISTRY = MetricsRegistry()
    AWARDS = REGISTRY.counter("kronlearn_awards_total", "Otorgamientos", ("issuer", "outcome"))
    AWARDS.inc(issuer="levels", outcome="applied")
    app.include_router(create_metrics_router(REGISTRY, token_provider=lambda: settings.METRICS_TOKEN))
"""

from __future__ import annotations

import math
import re
import secrets
from bisect import bisect_left
from collections.abc import Callable, Iterable, Sequence
from threading import Lock

from fastapi import APIRouter, Header, HTTPException, status
from fastapi.responses import PlainTextResponse

_NAME_RE = re.compile(r"^[a-zA-Z_:][a-zA-Z0-9_:]*$")
DEFAULT_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.15, 0.25, 0.5, 1.0, 2.5, 5.0)
CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _fmt(value: float) -> str:
    if math.isinf(value):
        return "+Inf" if value > 0 else "-Inf"
    return repr(float(value)) if not float(value).is_integer() else str(int(value))


def _labels(names: Sequence[str], values: Sequence[str], extra: str = "") -> str:
    parts = [f'{n}="{_escape(v)}"' for n, v in zip(names, values, strict=True)]
    if extra:
        parts.append(extra)
    return "{" + ",".join(parts) + "}" if parts else ""


class _Metric:
    kind = ""

    def __init__(self, name: str, documentation: str, labelnames: Iterable[str] = ()) -> None:
        if not _NAME_RE.match(name):
            raise ValueError(f"Nombre de métrica inválido: {name}")
        self.name = name
        self.documentation = documentation
        self.labelnames = tuple(labelnames)
        self._lock = Lock()

    def _key(self, labels: dict[str, str]) -> tuple[str, ...]:
        if set(labels) != set(self.labelnames):
            raise ValueError(f"{self.name} espera las etiquetas {self.labelnames}, recibió {tuple(labels)}")
        return tuple(str(labels[n]) for n in self.labelnames)

    def header(self) -> list[str]:
        return [f"# HELP {self.name} {self.documentation}", f"# TYPE {self.name} {self.kind}"]


class Counter(_Metric):
    kind = "counter"

    def __init__(self, name: str, documentation: str, labelnames: Iterable[str] = ()) -> None:
        super().__init__(name, documentation, labelnames)
        self._values: dict[tuple[str, ...], float] = {}

    def inc(self, amount: float = 1.0, **labels: str) -> None:
        if amount < 0:
            raise ValueError("Un contador solo puede aumentar")
        key = self._key(labels)
        with self._lock:
            self._values[key] = self._values.get(key, 0.0) + amount

    def value(self, **labels: str) -> float:
        with self._lock:
            return self._values.get(self._key(labels), 0.0)

    def render(self) -> list[str]:
        with self._lock:
            items = sorted(self._values.items())
        return self.header() + [f"{self.name}{_labels(self.labelnames, k)} {_fmt(v)}" for k, v in items]


class Histogram(_Metric):
    kind = "histogram"

    def __init__(
        self, name: str, documentation: str, labelnames: Iterable[str] = (), buckets: Sequence[float] = DEFAULT_BUCKETS
    ) -> None:
        super().__init__(name, documentation, labelnames)
        self.buckets = tuple(sorted(buckets))
        self._series: dict[tuple[str, ...], list[float]] = {}  # [count por bucket..., +Inf, sum]

    def observe(self, value: float, **labels: str) -> None:
        key = self._key(labels)
        index = bisect_left(self.buckets, value)
        with self._lock:
            series = self._series.setdefault(key, [0.0] * (len(self.buckets) + 2))
            series[index] += 1  # el acumulado se calcula al exponer
            series[-1] += value

    def count(self, **labels: str) -> int:
        with self._lock:
            series = self._series.get(self._key(labels))
            return int(sum(series[:-1])) if series else 0

    def render(self) -> list[str]:
        with self._lock:
            items = sorted((k, list(v)) for k, v in self._series.items())
        lines = self.header()
        for key, series in items:
            cumulative = 0.0
            for bound, hits in zip((*self.buckets, math.inf), series[:-1], strict=True):
                cumulative += hits
                le = f'le="{_fmt(bound)}"'
                lines.append(f"{self.name}_bucket{_labels(self.labelnames, key, le)} {_fmt(cumulative)}")
            lines.append(f"{self.name}_sum{_labels(self.labelnames, key)} {_fmt(series[-1])}")
            lines.append(f"{self.name}_count{_labels(self.labelnames, key)} {_fmt(cumulative)}")
        return lines


class MetricsRegistry:
    def __init__(self) -> None:
        self._metrics: dict[str, _Metric] = {}
        self._lock = Lock()

    def _register(self, metric: _Metric) -> _Metric:
        with self._lock:
            existing = self._metrics.get(metric.name)
            if existing is not None:
                if type(existing) is not type(metric) or existing.labelnames != metric.labelnames:
                    raise ValueError(f"La métrica {metric.name} ya existe con otra definición")
                return existing
            self._metrics[metric.name] = metric
            return metric

    def counter(self, name: str, documentation: str, labelnames: Iterable[str] = ()) -> Counter:
        return self._register(Counter(name, documentation, labelnames))  # type: ignore[return-value]

    def histogram(
        self, name: str, documentation: str, labelnames: Iterable[str] = (), buckets: Sequence[float] = DEFAULT_BUCKETS
    ) -> Histogram:
        return self._register(Histogram(name, documentation, labelnames, buckets))  # type: ignore[return-value]

    def render(self) -> str:
        with self._lock:
            metrics = list(self._metrics.values())
        lines: list[str] = []
        for metric in metrics:
            lines.extend(metric.render())
        return "\n".join(lines) + "\n"


def create_metrics_router(
    registry: MetricsRegistry, *, token_provider: Callable[[], str | None] | None = None
) -> APIRouter:
    """``GET /metrics``. Si ``token_provider`` devuelve un valor, se exige ``Authorization: Bearer <token>``
    (el formato que configura ``bearer_token`` en Prometheus); vacío deja el endpoint abierto, para usarlo
    solo en la red interna (nginx no lo expone)."""
    router = APIRouter(tags=["observability"])

    @router.get("/metrics", response_class=PlainTextResponse, include_in_schema=False)
    def metrics(authorization: str | None = Header(default=None)) -> PlainTextResponse:
        expected = (token_provider() if token_provider else None) or ""
        if expected:
            given = (authorization or "").removeprefix("Bearer ").strip()
            if not secrets.compare_digest(given.encode(), expected.encode()):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token de métricas inválido")
        return PlainTextResponse(registry.render(), media_type=CONTENT_TYPE)

    return router
