"""Orquestación DSAR: exportación y supresión propagadas a los servicios de dominio (Ciclo 4)."""

import httpx
from fastapi.testclient import TestClient

INTERNAL_KEY = "profile:profile-secret"  # la clave propia de profile en _build_test_app


def install_fake_services(monkeypatch, failing: set[str] | None = None, calls: list | None = None):
    """Reemplaza el cliente HTTP del orquestador por servicios simulados.

    ``failing``: nombres de servicio (host) que responden 503.
    """
    from kronlearn_shared.http import InternalServiceClient

    from app.services.privacy_orchestrator import PrivacyOrchestrator

    failing = failing or set()

    def handler(request: httpx.Request) -> httpx.Response:
        service = request.url.host
        if calls is not None:
            calls.append((request.method, service, request.url.path, request.headers.get("X-API-KEY")))
        if service in failing:
            return httpx.Response(503, json={"error_code": "service_unavailable"})
        if request.method == "GET":
            return httpx.Response(200, json={"service": service, "user_ref": request.url.path.split("/")[-2]})
        return httpx.Response(200, json={"service": service, "erased": True})

    fake = InternalServiceClient()
    fake._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(PrivacyOrchestrator, "_http", fake)


def _app(tmp_path, monkeypatch):
    from kronlearn_shared.security import load_public_key_cached
    from test_profile_unified import _build_test_app

    load_public_key_cached.cache_clear()  # cada prueba firma con un par de claves nuevo
    # El servicio simulado se identifica por el host: cada URL usa el nombre del destino.
    for name in ("GAMIFICATION", "CURRICULUM", "EVALUATION", "CHALLENGES", "CERTIFICATES", "COACHING",
                 "ACTIVITIES", "NOTIFICATIONS"):
        monkeypatch.setenv(f"{name}_URL", f"http://{name.lower()}")
    monkeypatch.setenv("LEARNING_PATHS_URL", "http://learning-paths")
    return _build_test_app(tmp_path, monkeypatch)


def test_export_includes_every_domain_service(tmp_path, monkeypatch):
    app, token = _app(tmp_path, monkeypatch)
    calls: list = []
    install_fake_services(monkeypatch, calls=calls)
    with TestClient(app) as client:
        body = client.get("/api/v1/privacy/export", headers={"Authorization": f"Bearer {token}"}).json()

    assert set(body["services"]) == {
        "gamification", "curriculum", "evaluation", "coaching", "activities", "learning-paths", "notifications"
    }
    assert body["unavailable_services"] == []
    gets = {(svc, path) for method, svc, path, _ in calls if method == "GET"}
    assert ("gamification", "/api/v1/gamification/internal/users/user-101/export") in gets
    assert all(key == INTERNAL_KEY for *_, key in calls)


def test_erasure_reaches_all_services_and_completes(tmp_path, monkeypatch):
    app, token = _app(tmp_path, monkeypatch)
    calls: list = []
    install_fake_services(monkeypatch, calls=calls)
    with TestClient(app) as client:
        body = client.delete("/api/v1/privacy/me", headers={"Authorization": f"Bearer {token}"}).json()
        dsar = client.get("/api/v1/privacy/dsar", headers={"Authorization": f"Bearer {token}"}).json()

    assert body["status"] == "erased"
    assert body["services"] == {
        s: "erased"
        for s in (
            "gamification", "curriculum", "evaluation", "challenges", "certificates",
            "coaching", "activities", "learning-paths", "notifications",
        )
    }
    assert ("DELETE", "coaching", "/api/v1/coaching/internal/privacy/erasure/user-101", INTERNAL_KEY) in calls
    assert ("DELETE", "learning-paths", "/api/v1/levels/internal/privacy/erasure/user-101", INTERNAL_KEY) in calls
    assert ("DELETE", "gamification", "/api/v1/gamification/internal/users/user-101", INTERNAL_KEY) in calls
    assert ("POST", "challenges", "/api/v1/challenges/internal/erasure/user-101", INTERNAL_KEY) in calls
    assert dsar[0]["request_type"] == "delete" and dsar[0]["status"] == "completed"


def test_partial_erasure_stays_pending_and_retry_completes_it(tmp_path, monkeypatch):
    app, token = _app(tmp_path, monkeypatch)
    install_fake_services(monkeypatch, failing={"gamification"})
    with TestClient(app) as client:
        body = client.delete("/api/v1/privacy/me", headers={"Authorization": f"Bearer {token}"}).json()
        assert body["status"] == "partial"
        assert body["services"]["gamification"] == "pending"
        assert body["services"]["challenges"] == "erased"
        dsar = client.get("/api/v1/privacy/dsar", headers={"Authorization": f"Bearer {token}"}).json()
        assert dsar[0]["status"] == "partial"

        # El reintento exige la clave de un servicio autorizado (ops o profile).
        assert client.post("/api/v1/privacy/internal/erasure/retry").status_code == 401
        other = {"X-API-KEY": "coaching:coaching-secret"}
        assert client.post("/api/v1/privacy/internal/erasure/retry", headers=other).status_code == 403

        # Gamificación sigue caída: queda pendiente.
        retry = client.post("/api/v1/privacy/internal/erasure/retry", headers={"X-API-KEY": INTERNAL_KEY}).json()
        assert retry == {"processed": 1, "completed": 0, "still_pending": 1}

        # Se recupera: el reintento solo llama a gamificación y completa la solicitud.
        calls: list = []
        install_fake_services(monkeypatch, calls=calls)
        retry = client.post("/api/v1/privacy/internal/erasure/retry", headers={"X-API-KEY": INTERNAL_KEY}).json()
        assert retry == {"processed": 1, "completed": 1, "still_pending": 0}
        assert {svc for _, svc, _, _ in calls} == {"gamification"}
        dsar = client.get("/api/v1/privacy/dsar", headers={"Authorization": f"Bearer {token}"}).json()
        assert dsar[0]["status"] == "completed"


def test_export_reports_unavailable_services_as_partial(tmp_path, monkeypatch):
    app, token = _app(tmp_path, monkeypatch)
    install_fake_services(monkeypatch, failing={"evaluation"})
    with TestClient(app) as client:
        body = client.get("/api/v1/privacy/export", headers={"Authorization": f"Bearer {token}"}).json()
        dsar = client.get("/api/v1/privacy/dsar", headers={"Authorization": f"Bearer {token}"}).json()
    assert body["unavailable_services"] == ["evaluation"]
    assert "evaluation" not in body["services"]
    assert dsar[0]["status"] == "partial"


def test_erasure_removes_profile_data_from_outbox_but_keeps_its_own_record(tmp_path, monkeypatch):
    app, token = _app(tmp_path, monkeypatch)
    install_fake_services(monkeypatch)
    import app.db.session as session_mod
    from sqlalchemy import select

    from app.models.profile import OutboxEventRecord

    with session_mod.SessionLocal() as db:
        db.add(OutboxEventRecord(event_type="profile.learner_profile_ready", aggregate_id="user-101",
                                 payload={"age": 28, "interests": ["x"]}, status="pending"))
        db.add(OutboxEventRecord(event_type="profile.learner_profile_ready", aggregate_id="otra-persona",
                                 payload={"age": 40}, status="pending"))
        db.commit()

    with TestClient(app) as client:
        assert client.delete("/api/v1/privacy/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
        # Las rutas de outbox genéricas ya no existen: nadie puede listar payloads ni cerrar eventos de supresión.
        assert client.get("/api/v1/profile/outbox/pending", headers={"X-API-KEY": INTERNAL_KEY}).status_code in (404, 405)

    with session_mod.SessionLocal() as db:
        rows = {(e.aggregate_id, e.event_type) for e in db.scalars(select(OutboxEventRecord))}
    assert rows == {
        ("otra-persona", "profile.learner_profile_ready"),
        ("user-101", "privacy.user_erasure_requested"),
    }

