"""Seguridad inter-servicio (POST /points/add-internal: API key, contrato, idempotencia persistente) y salud."""

from unittest.mock import patch

from conftest import INTERNAL_HEADERS, LEVELS_KEY, bearer, ledger_rows, service_bearer

URL = "/api/v1/gamification/points/add-internal"


def _award(client, user_ref="u1", points=50, headers=INTERNAL_HEADERS, **extra):
    return client.post(URL, json={"user_ref": user_ref, "points": points, **extra}, headers=headers)


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ready_checks_database(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["checks"]["database"] == "up"


def test_rejects_missing_api_key_with_standard_error(client):
    r = _award(client, headers={})
    assert r.status_code == 401
    body = r.json()
    assert body["error_code"] == "unauthorized"
    assert body["detail"] == "Credenciales de servicio (Bearer o X-API-KEY) requeridas"
    assert body["trace_id"]


def test_rejects_invalid_api_key(client):
    assert _award(client, headers={"X-API-KEY": "arbitrary-non-empty-string"}).status_code == 403


def test_award_returns_contract_and_records_ledger(client, app_and_engine):
    r = _award(client, reason="Nivel completado", source="level_passed", source_ref="lvl-1", idempotency_key="k1")
    assert r.status_code == 200
    body = r.json()
    assert body["requested_delta"] == 50
    assert body["applied_delta"] == 50
    assert body["delta_points"] == 50
    assert body["total_points"] == 50
    assert body["duplicate"] is False
    assert body["transaction_id"]

    rows = ledger_rows(app_and_engine[1], "u1")
    assert [(r.delta_applied, r.balance_after, r.source, r.issuer_service, r.reason) for r in rows] == [
        (50, 50, "level_passed", "unknown", "Nivel completado")
    ]


def test_rejects_invalid_payloads(client):
    assert _award(client, points=999999).status_code == 422
    assert _award(client, points=0).status_code == 422
    assert _award(client, source="invented").status_code == 422


def test_balance_never_goes_below_zero_and_reports_applied_delta(client):
    """Regresión H17: la respuesta informa el delta realmente aplicado."""
    _award(client, points=5)
    r = _award(client, points=-50, reason="penalty")
    assert r.status_code == 200
    assert r.json()["requested_delta"] == -50
    assert r.json()["applied_delta"] == -5
    assert r.json()["total_points"] == 0


def test_same_idempotency_key_does_not_duplicate(client, app_and_engine):
    first = _award(client, idempotency_key="k1")
    retry = _award(client, idempotency_key="k1")
    assert first.json()["total_points"] == 50
    assert retry.status_code == 200
    assert retry.json()["duplicate"] is True
    assert retry.json()["applied_delta"] == 0
    assert retry.json()["total_points"] == 50
    assert retry.json()["transaction_id"] == first.json()["transaction_id"]
    assert len(ledger_rows(app_and_engine[1], "u1")) == 1


def test_idempotency_key_is_scoped_per_user_and_issuer(client):
    _award(client, user_ref="u1", points=10, idempotency_key="k1")
    assert _award(client, user_ref="u2", points=10, idempotency_key="k1").json()["duplicate"] is False
    # Mismo usuario y clave, otro emisor identificado por su API key: no colisiona.
    other = _award(client, user_ref="u1", points=10, idempotency_key="k1", headers={"X-API-KEY": LEVELS_KEY})
    assert other.json()["duplicate"] is False
    assert other.json()["total_points"] == 20


def test_issuer_service_is_identified_from_prefixed_key(client, app_and_engine):
    _award(client, user_ref="u-lvl", points=20, idempotency_key="level-pass:l1", headers={"X-API-KEY": LEVELS_KEY})
    assert ledger_rows(app_and_engine[1], "u-lvl")[0].issuer_service == "levels"


def test_retry_after_database_failure_awards_points_once(client, app_and_engine):
    """Regresión H01: un fallo de BD revierte todo y no consume la clave de idempotencia."""
    from app.repositories.points_repository import PointsRepository

    with patch.object(PointsRepository, "set_balance", side_effect=RuntimeError("db down")):
        failed = _award(client, user_ref="u-retry", points=40, idempotency_key="evt-1")
    assert failed.status_code == 500
    assert failed.json()["error_code"] == "internal_error"
    assert ledger_rows(app_and_engine[1], "u-retry") == []

    retried = _award(client, user_ref="u-retry", points=40, idempotency_key="evt-1")
    assert retried.json()["applied_delta"] == 40
    assert retried.json()["total_points"] == 40
    assert _award(client, user_ref="u-retry", points=40, idempotency_key="evt-1").json()["duplicate"] is True


def test_award_without_idempotency_key_is_accepted_but_warned(client, caplog):
    with caplog.at_level("WARNING"):
        assert _award(client, points=5).json()["total_points"] == 5
        assert _award(client, points=5).json()["total_points"] == 10
    assert any("sin idempotency_key" in rec.getMessage() for rec in caplog.records)


def test_ledger_sum_always_matches_balance(client, app_and_engine):
    for points in (30, -10, -100, 25, 7):
        _award(client, user_ref="u-sum", points=points)
    rows = ledger_rows(app_and_engine[1], "u-sum")
    balance = client.get("/api/v1/gamification/points/me", headers=bearer("u-sum")).json()["total_points"]
    assert balance == 32
    assert sum(r.delta_applied for r in rows) == balance
    assert all(r.balance_after >= 0 for r in rows)


def test_award_accepts_kroniam_service_account_and_rejects_human_token(client, app_and_engine):
    res = _award(
        client,
        user_ref="u-svc-gam",
        points=25,
        idempotency_key="svc-lvl-1",
        headers=service_bearer("levels"),
    )
    assert res.status_code == 200, res.text
    assert ledger_rows(app_and_engine[1], "u-svc-gam")[0].issuer_service == "levels"

    # Un token de servicio no puede usar rutas humanas.
    assert client.get("/api/v1/gamification/points/me", headers=service_bearer("levels")).status_code == 401

    # Un token humano (incluso con rol service.levels) no puede usar rutas internas.
    spoof = _award(client, user_ref="u-svc-gam", points=10, headers=bearer("u-human", groups=("service.levels",)))
    assert spoof.status_code == 401
