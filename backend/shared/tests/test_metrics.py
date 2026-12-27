"""Registro de métricas Prometheus: formato de texto, etiquetas, histogramas y protección por token."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.observability import MetricsRegistry, create_metrics_router


def test_counter_renders_labels_and_escapes_values():
    registry = MetricsRegistry()
    counter = registry.counter("demo_total", "Demo", ("issuer", "outcome"))
    counter.inc(issuer="levels", outcome="applied")
    counter.inc(2, issuer="levels", outcome="applied")
    counter.inc(issuer='a"b', outcome="error")
    text = registry.render()
    assert "# TYPE demo_total counter" in text
    assert 'demo_total{issuer="levels",outcome="applied"} 3' in text
    assert 'demo_total{issuer="a\\"b",outcome="error"} 1' in text
    assert counter.value(issuer="levels", outcome="applied") == 3


def test_counter_rejects_wrong_labels_and_negative_increments():
    counter = MetricsRegistry().counter("demo_total", "Demo", ("issuer",))
    with pytest.raises(ValueError):
        counter.inc(user_ref="u-1")
    with pytest.raises(ValueError):
        counter.inc(-1, issuer="levels")


def test_histogram_buckets_are_cumulative():
    registry = MetricsRegistry()
    hist = registry.histogram("lat_seconds", "Latencia", ("endpoint",), buckets=(0.1, 0.5))
    for value in (0.05, 0.1, 0.3, 2.0):
        hist.observe(value, endpoint="ranking")
    text = registry.render()
    assert 'lat_seconds_bucket{endpoint="ranking",le="0.1"} 2' in text
    assert 'lat_seconds_bucket{endpoint="ranking",le="0.5"} 3' in text
    assert 'lat_seconds_bucket{endpoint="ranking",le="+Inf"} 4' in text
    assert 'lat_seconds_count{endpoint="ranking"} 4' in text
    assert 'lat_seconds_sum{endpoint="ranking"} 2.45' in text
    assert hist.count(endpoint="ranking") == 4


def test_registering_same_name_returns_existing_or_fails_on_conflict():
    registry = MetricsRegistry()
    first = registry.counter("x_total", "X", ("a",))
    assert registry.counter("x_total", "X", ("a",)) is first
    with pytest.raises(ValueError):
        registry.histogram("x_total", "X", ("a",))


def test_metrics_endpoint_requires_bearer_token_when_configured():
    registry = MetricsRegistry()
    registry.counter("x_total", "X").inc()
    token = {"value": "s3cret"}
    app = FastAPI()
    app.include_router(create_metrics_router(registry, token_provider=lambda: token["value"]))
    client = TestClient(app)

    assert client.get("/metrics").status_code == 401
    assert client.get("/metrics", headers={"Authorization": "Bearer otro"}).status_code == 401
    ok = client.get("/metrics", headers={"Authorization": "Bearer s3cret"})
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("text/plain; version=0.0.4")
    assert "x_total 1" in ok.text

    token["value"] = ""
    assert client.get("/metrics").status_code == 200
