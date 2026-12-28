"""Tests para observabilidad (/health, /ready, X-Trace-ID) y CORS seguro."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from kronlearn_shared.cors import build_cors_config
from kronlearn_shared.observability import CorrelationIdMiddleware, create_health_router


def test_cors_rejects_wildcard_with_credentials():
    with pytest.raises(ValueError):
        build_cors_config("*", allow_credentials=True)

    cfg = build_cors_config("http://localhost:4200, https://app.kronlearn.ai", allow_credentials=True)
    assert cfg.allow_origins == ["http://localhost:4200", "https://app.kronlearn.ai"]


def test_health_ready_and_trace_id_middleware():
    app = FastAPI()
    app.add_middleware(CorrelationIdMiddleware)
    app.include_router(create_health_router("test-service", db_check_fn=lambda: True))

    client = TestClient(app)
    r_health = client.get("/health", headers={"X-Trace-ID": "trace-abc-123"})
    assert r_health.status_code == 200
    assert r_health.json()["service"] == "test-service"
    assert r_health.headers["X-Trace-ID"] == "trace-abc-123"

    r_ready = client.get("/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"


def test_ready_returns_503_when_db_down():
    app = FastAPI()
    app.include_router(create_health_router("test-service", db_check_fn=lambda: False))
    client = TestClient(app)
    assert client.get("/ready").status_code == 503
