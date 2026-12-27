"""Ciclo 4: derechos DSAR, ocultarse del leaderboard, tope diario por emisor y límite de tasa."""

import pytest
from kronlearn_shared.security import pseudonymize_ref
from sqlalchemy import text

from conftest import INTERNAL_HEADERS, LEVELS_KEY, TEST_SALT, bearer

G = "/api/v1/gamification"
LEVELS = {"X-API-KEY": LEVELS_KEY}


def award(client, user, points, key, headers=INTERNAL_HEADERS, source="level_passed"):
    return client.post(
        f"{G}/points/add-internal",
        json={"user_ref": user, "points": points, "source": source, "idempotency_key": key},
        headers=headers,
    )


USER_TABLES = frozenset(
    {
        "user_points",
        "points_transactions",
        "user_badges",
        "user_streaks",
        "user_study_days",
        "points_award_rejections",
    }
)


def count(engine, table, user):
    assert table in USER_TABLES, table
    with engine.connect() as conn:
        return conn.execute(
            text(f"SELECT COUNT(*) FROM {table} WHERE user_ref = :u"),  # noqa: S608 - tabla de una lista fija
            {"u": user},
        ).scalar_one()


# --- Ocultarse del leaderboard ------------------------------------------------------------------------


def test_preferences_default_to_visible_and_require_auth(client):
    assert client.get(f"{G}/preferences/me").status_code == 401
    assert client.get(f"{G}/preferences/me", headers=bearer("ana")).json() == {"show_in_leaderboard": True}


def test_hidden_user_disappears_without_leaving_gaps(client):
    for user, pts, key in (("ana", 300, "a"), ("beto", 200, "b"), ("carla", 100, "c")):
        assert award(client, user, pts, key).status_code == 200
    r = client.put(f"{G}/preferences/me", json={"show_in_leaderboard": False}, headers=bearer("beto"))
    assert r.status_code == 200 and r.json() == {"show_in_leaderboard": False}

    board = client.get(f"{G}/ranking", headers=bearer("carla")).json()
    assert [(e["rank"], e["total_points"]) for e in board] == [(1, 300), (2, 100)]
    assert pseudonymize_ref("beto", salt=TEST_SALT) not in {e["handle"] for e in board}

    me = client.get(f"{G}/ranking/me", headers=bearer("beto")).json()
    assert me["hidden"] is True and me["rank"] == 2  # posición que tendría entre los visibles
    assert client.get(f"{G}/ranking/me", headers=bearer("carla")).json()["rank"] == 2


def test_user_can_hide_before_earning_xp_and_reappear(client):
    client.put(f"{G}/preferences/me", json={"show_in_leaderboard": False}, headers=bearer("nuevo"))
    award(client, "nuevo", 50, "n1")
    assert client.get(f"{G}/ranking", headers=bearer("nuevo")).json() == []
    client.put(f"{G}/preferences/me", json={"show_in_leaderboard": True}, headers=bearer("nuevo"))
    assert len(client.get(f"{G}/ranking", headers=bearer("nuevo")).json()) == 1


def test_hidden_handles_are_internal(client):
    client.put(f"{G}/preferences/me", json={"show_in_leaderboard": False}, headers=bearer("beto"))
    assert client.get(f"{G}/internal/leaderboard/hidden-handles").status_code == 401
    body = client.get(f"{G}/internal/leaderboard/hidden-handles", headers=INTERNAL_HEADERS).json()
    assert body == {"handles": [pseudonymize_ref("beto", salt=TEST_SALT)]}


# --- Exportación y supresión (DSAR) -----------------------------------------------------------------


def test_export_contains_all_user_data_but_not_third_parties(client):
    award(client, "ana", 5000, "k1")
    client.post(
        f"{G}/points/add",
        json={"target_user_ref": "ana", "points": -10, "reason": "Corrección de prueba"},
        headers=bearer("admin-1", ("admin",)),
    )
    assert client.get(f"{G}/internal/users/ana/export").status_code == 401
    body = client.get(f"{G}/internal/users/ana/export", headers=INTERNAL_HEADERS).json()
    assert body["total_points"] == 4990
    assert [t["delta_applied"] for t in body["transactions"]] == [5000, -10]
    assert all("actor_ref" not in t for t in body["transactions"])
    assert [b["badge_code"] for b in body["badges"]] == ["BADGE-TIER-2-PRACTICANTE"]
    assert body["streak"]["current_streak"] == 1 and len(body["study_days"]) == 1
    assert body["preferences"] == {"show_in_leaderboard": True}


def test_erasure_removes_every_row_and_is_idempotent(client, app_and_engine):
    _, engine = app_and_engine
    award(client, "ana", 5000, "k1")
    award(client, "beto", 100, "k2")
    client.put(f"{G}/preferences/me", json={"show_in_leaderboard": False}, headers=bearer("ana"))

    r = client.delete(f"{G}/internal/users/ana", headers=INTERNAL_HEADERS)
    assert r.status_code == 200
    assert r.json()["deleted"]["points_transactions"] == 1 and r.json()["deleted"]["user_badges"] == 1
    for table in ("user_points", "points_transactions", "user_badges", "user_streaks", "user_study_days"):
        assert count(engine, table, "ana") == 0, table
    assert count(engine, "user_points", "beto") == 1  # nadie más se ve afectado

    again = client.delete(f"{G}/internal/users/ana", headers=INTERNAL_HEADERS).json()
    assert sum(again["deleted"].values()) == 0
    assert client.get(f"{G}/points/me", headers=bearer("ana")).json()["total_points"] == 0


def test_erasing_an_admin_anonymizes_their_trace_in_others_ledgers(client, app_and_engine):
    _, engine = app_and_engine
    client.post(
        f"{G}/points/add",
        json={"target_user_ref": "ana", "points": 30, "reason": "Bonificación manual"},
        headers=bearer("admin-1", ("admin",)),
    )
    r = client.delete(f"{G}/internal/users/admin-1", headers=INTERNAL_HEADERS).json()
    assert r["actor_refs_redacted"] == 1
    with engine.connect() as conn:
        assert conn.execute(text("SELECT actor_ref FROM points_transactions")).scalar_one() == "erased"


def test_erasure_requires_internal_key(client):
    assert client.delete(f"{G}/internal/users/ana").status_code == 401
    assert client.delete(f"{G}/internal/users/ana", headers={"X-API-KEY": "wrong"}).status_code == 403


# --- Tope diario por servicio emisor ----------------------------------------------------------------



@pytest.fixture
def daily_cap(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "POINTS_DAILY_CAP_PER_ISSUER", 2000)


def test_daily_cap_rejects_with_429_and_records_the_attempt(daily_cap, client, app_and_engine):
    _, engine = app_and_engine
    assert award(client, "ana", 1990, "k1", headers=LEVELS).status_code == 200
    r = award(client, "ana", 50, "k2", headers=LEVELS)
    assert r.status_code == 429
    assert r.json()["error_code"] == "rate_limited"
    assert 0 < int(r.headers["Retry-After"]) <= 86_400
    assert client.get(f"{G}/points/me", headers=bearer("ana")).json()["total_points"] == 1990
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT issuer_service, source, points, reason, idempotency_key FROM points_award_rejections")
        ).one()
    assert tuple(row) == ("levels", "level_passed", 50, "daily_cap", "k2")


def test_daily_cap_is_per_issuer_and_user_and_spares_admins_and_penalties(daily_cap, client):
    assert award(client, "ana", 2000, "k1", headers=LEVELS).status_code == 200
    assert award(client, "ana", 10, "k2").status_code == 200  # otro emisor (unknown)
    assert award(client, "beto", 2000, "k3", headers=LEVELS).status_code == 200  # otro usuario
    assert award(client, "ana", -100, "k4", headers=LEVELS).status_code == 200  # un descuento no suma al tope
    admin = client.post(
        f"{G}/points/add",
        json={"target_user_ref": "ana", "points": 3000, "reason": "Ajuste administrativo"},
        headers=bearer("admin-1", ("admin",)),
    )
    assert admin.status_code == 200


def test_retry_of_an_already_applied_award_stays_a_duplicate_after_the_cap(daily_cap, client):
    assert award(client, "ana", 2000, "k1", headers=LEVELS).status_code == 200
    again = award(client, "ana", 2000, "k1", headers=LEVELS)
    assert again.status_code == 200 and again.json()["duplicate"] is True


def test_cap_disabled_with_zero(client):
    # El entorno de pruebas usa POINTS_DAILY_CAP_PER_ISSUER=0 (ver conftest): sin tope.
    for i in range(3):
        assert award(client, "ana", 5000, f"k{i}", headers=LEVELS).status_code == 200


# --- Límite de tasa por usuario ---------------------------------------------------------------------


def test_user_write_rate_limit_returns_429_per_user(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "RATE_LIMIT_WRITES_PER_MINUTE", 2)
    body = {"show_in_leaderboard": True}
    for _ in range(2):
        assert client.put(f"{G}/preferences/me", json=body, headers=bearer("ana")).status_code == 200
    blocked = client.put(f"{G}/preferences/me", json=body, headers=bearer("ana"))
    assert blocked.status_code == 429 and "Retry-After" in blocked.headers
    assert client.put(f"{G}/preferences/me", json=body, headers=bearer("beto")).status_code == 200
    assert client.get(f"{G}/preferences/me", headers=bearer("ana")).status_code == 200  # lecturas aparte
