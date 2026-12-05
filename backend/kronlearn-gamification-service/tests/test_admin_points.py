"""POST /points/add (ajuste administrativo auditado), saldo e historial del propio usuario."""

from conftest import INTERNAL_HEADERS, bearer, ledger_rows, make_token

ADMIN = bearer("admin1", ("admin",))


def _adjust(client, headers=ADMIN, **body):
    payload = {"target_user_ref": "alumno", "points": 30, "reason": "Corrección de evaluación", **body}
    return client.post("/api/v1/gamification/points/add", json=payload, headers=headers)


def test_regular_user_cannot_adjust_points(client):
    assert _adjust(client, headers=bearer("u1")).status_code == 403


def test_admin_adjustment_is_recorded_with_actor_and_reason(client, app_and_engine):
    r = _adjust(client)
    assert r.status_code == 200
    assert r.json()["user_ref"] == "alumno"
    assert r.json()["total_points"] == 30
    row = ledger_rows(app_and_engine[1], "alumno")[0]
    assert (row.source, row.issuer_service, row.actor_ref, row.reason) == (
        "admin_adjustment",
        "admin",
        "admin1",
        "Corrección de evaluación",
    )


def test_admin_adjustment_requires_target_reason_and_limit(client):
    assert client.post(
        "/api/v1/gamification/points/add", json={"points": 30, "reason": "x" * 5}, headers=ADMIN
    ).status_code == 422
    assert _adjust(client, reason="").status_code == 422
    assert _adjust(client, points=0).status_code == 422
    over = _adjust(client, points=5001)
    assert over.status_code == 422
    assert "límite" in over.json()["message"]


def test_points_me_requires_auth(client):
    assert client.get("/api/v1/gamification/points/me").status_code == 401


def test_points_me_defaults_to_zero(client):
    r = client.get("/api/v1/gamification/points/me", headers=bearer("nuevo"))
    assert r.status_code == 200
    body = r.json()
    # Los campos 1.x se conservan; el Ciclo 2 agrega rango y avance.
    assert body["user_ref"] == "nuevo" and body["total_points"] == 0
    assert body["tier"]["name"] == "Explorador"


def test_refresh_token_is_rejected(client):
    token = make_token("u1", token_type="refresh")
    r = client.get("/api/v1/gamification/points/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_history_is_paginated_newest_first_and_hides_issuer(client):
    for i, points in enumerate((10, 20, -5)):
        client.post(
            "/api/v1/gamification/points/add-internal",
            json={"user_ref": "hist", "points": points, "reason": f"mov-{i}", "idempotency_key": f"h{i}"},
            headers=INTERNAL_HEADERS,
        )
    page1 = client.get("/api/v1/gamification/points/me/history?limit=2", headers=bearer("hist")).json()
    assert [item["reason"] for item in page1["items"]] == ["mov-2", "mov-1"]
    assert page1["items"][0]["delta"] == -5
    assert page1["items"][0]["balance_after"] == 25
    assert page1["next_offset"] == 2
    assert "issuer_service" not in page1["items"][0] and "actor_ref" not in page1["items"][0]

    page2 = client.get("/api/v1/gamification/points/me/history?limit=2&offset=2", headers=bearer("hist")).json()
    assert [item["reason"] for item in page2["items"]] == ["mov-0"]
    assert page2["next_offset"] is None

    other = client.get("/api/v1/gamification/points/me/history", headers=bearer("otro")).json()
    assert other == {"items": [], "next_offset": None}
