"""GET /ranking (público, seudonimizado) y GET /ranking/admin."""

from kronlearn_shared.security import pseudonymize_ref

from conftest import INTERNAL_HEADERS, TEST_SALT, bearer

ADD = "/api/v1/gamification/points/add-internal"


def _seed(client):
    for user_ref, points in (("ana", 120), ("beto", 300), ("carla", 120)):
        client.post(ADD, json={"user_ref": user_ref, "points": points}, headers=INTERNAL_HEADERS)


def test_student_can_read_public_ranking(client):
    """Regresión H05: un estudiante no debe recibir 403 en el ranking."""
    _seed(client)
    r = client.get("/api/v1/gamification/ranking", headers=bearer("ana"))
    assert r.status_code == 200


def test_public_ranking_never_exposes_user_ref(client):
    """Regresión H11: el ranking público solo expone handles seudonimizados."""
    _seed(client)
    body = client.get("/api/v1/gamification/ranking", headers=bearer("ana")).json()
    assert all(set(entry) == {"rank", "handle", "total_points", "is_me", "hidden"} for entry in body)
    raw_refs = {"ana", "beto", "carla"}
    assert not any(entry["handle"] in raw_refs for entry in body)
    assert all(entry["handle"].startswith("anon:") for entry in body)


def test_handle_matches_shared_pseudonymization(client):
    """El handle debe coincidir con el que usa challenges-service (misma sal)."""
    _seed(client)
    body = client.get("/api/v1/gamification/ranking", headers=bearer("ana")).json()
    assert body[0]["handle"] == pseudonymize_ref("beto", salt=TEST_SALT)


def test_ranking_order_is_deterministic_and_marks_me(client):
    _seed(client)
    body = client.get("/api/v1/gamification/ranking", headers=bearer("carla")).json()
    # Ranking de competición: el empate a 120 comparte la posición 2 y nadie queda 3.º
    assert [e["rank"] for e in body] == [1, 2, 2]
    assert [e["total_points"] for e in body] == [300, 120, 120]
    # Dentro del empate, orden de lista por user_ref ascendente (ana antes que carla).
    assert [e["is_me"] for e in body] == [False, False, True]


def test_ranking_limit_validation(client):
    r = client.get("/api/v1/gamification/ranking?limit=1000", headers=bearer("ana"))
    assert r.status_code == 422


def test_admin_ranking_forbidden_for_students(client):
    assert client.get("/api/v1/gamification/ranking/admin", headers=bearer("ana")).status_code == 403


def test_admin_ranking_includes_user_ref(client):
    _seed(client)
    body = client.get("/api/v1/gamification/ranking/admin", headers=bearer("root", ("admin",))).json()
    assert body[0]["user_ref"] == "beto"
    assert body[0]["handle"] == pseudonymize_ref("beto", salt=TEST_SALT)


def _award(client, user_ref, points, key):
    r = client.post(
        ADD, json={"user_ref": user_ref, "points": points, "idempotency_key": key}, headers=INTERNAL_HEADERS
    )
    assert r.status_code == 200


def test_ranking_is_paginated_with_global_positions(client):
    for i in range(12):
        _award(client, f"u{i:02d}", 100 + i, f"k{i}")
    page2 = client.get("/api/v1/gamification/ranking?limit=5&offset=5", headers=bearer("u00")).json()
    assert [e["rank"] for e in page2] == [6, 7, 8, 9, 10]
    assert [e["total_points"] for e in page2] == [106, 105, 104, 103, 102]


def test_my_position_outside_the_visible_page(client):
    for i in range(12):
        _award(client, f"u{i:02d}", 100 + i, f"k{i}")
    top = client.get("/api/v1/gamification/ranking?limit=10", headers=bearer("u00")).json()
    assert not any(e["is_me"] for e in top)
    me = client.get("/api/v1/gamification/ranking/me", headers=bearer("u00")).json()
    assert me == {
        "rank": 12,
        "handle": pseudonymize_ref("u00", salt=TEST_SALT),
        "total_points": 100,
        "is_me": True,
        "hidden": False,
    }


def test_my_position_shares_rank_on_ties_and_counts_new_users(client):
    _seed(client)  # beto 300, ana 120, carla 120
    assert client.get("/api/v1/gamification/ranking/me", headers=bearer("carla")).json()["rank"] == 2
    nuevo = client.get("/api/v1/gamification/ranking/me", headers=bearer("nuevo")).json()
    assert nuevo["rank"] == 4 and nuevo["total_points"] == 0


def test_ranking_me_requires_auth(client):
    assert client.get("/api/v1/gamification/ranking/me").status_code == 401


def test_cached_page_is_invalidated_by_a_new_award(client):
    _award(client, "ana", 100, "k1")
    _award(client, "beto", 50, "k2")
    first = client.get("/api/v1/gamification/ranking", headers=bearer("beto")).json()
    assert first[0]["is_me"] is False
    _award(client, "beto", 100, "k3")
    again = client.get("/api/v1/gamification/ranking", headers=bearer("beto")).json()
    assert again[0]["is_me"] is True and again[0]["total_points"] == 150


def test_cache_is_shared_between_viewers_but_is_me_is_not(client):
    _seed(client)
    as_ana = client.get("/api/v1/gamification/ranking", headers=bearer("ana")).json()
    as_beto = client.get("/api/v1/gamification/ranking", headers=bearer("beto")).json()
    assert [e["is_me"] for e in as_ana] == [False, True, False]
    assert [e["is_me"] for e in as_beto] == [True, False, False]
