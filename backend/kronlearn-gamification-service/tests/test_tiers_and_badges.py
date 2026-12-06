"""Rangos e insignias persistidas (Ciclo 2): gamificación es la única fuente."""

from conftest import INTERNAL_HEADERS, bearer

AWARD = "/api/v1/gamification/points/add-internal"
ADMIN = "/api/v1/gamification/points/add"


def award(client, points, key, user="u1", source="other"):
    r = client.post(
        AWARD,
        json={"user_ref": user, "points": points, "source": source, "idempotency_key": key},
        headers=INTERNAL_HEADERS,
    )
    assert r.status_code == 200, r.text
    return r.json()


def badges(client, user="u1"):
    r = client.get("/api/v1/gamification/badges/me", headers=bearer(user))
    assert r.status_code == 200
    return r.json()


def test_points_me_returns_balance_with_tier_and_progress(client):
    award(client, 7500, "k1")
    body = client.get("/api/v1/gamification/points/me", headers=bearer("u1")).json()
    assert body["user_ref"] == "u1" and body["total_points"] == 7500  # forma 1.x intacta
    assert body["tier"] == {"level": 2, "code": "practicante", "name": "Practicante", "min_points": 5000}
    assert body["next_tier"]["name"] == "Especialista"
    assert body["points_to_next_tier"] == 2500
    assert body["tier_progress"] == 0.5


def test_new_user_is_explorer_with_explorer_unlocked(client):
    body = client.get("/api/v1/gamification/points/me", headers=bearer("nuevo")).json()
    assert body["total_points"] == 0 and body["tier"]["name"] == "Explorador"
    items = badges(client, "nuevo")["items"]
    assert [i["title"] for i in items] == ["Explorador", "Practicante", "Especialista", "Estratega", "Maestro"]
    assert [i["unlocked"] for i in items] == [True, False, False, False, False]


def test_top_tier_has_no_next_tier(client):
    for i in range(3):
        award(client, 10_000, f"k{i}")
    body = client.get("/api/v1/gamification/points/me", headers=bearer("u1")).json()
    assert body["tier"]["name"] == "Maestro"
    assert body["next_tier"] is None and body["points_to_next_tier"] is None
    assert body["tier_progress"] == 1.0


def test_crossing_threshold_persists_badge_and_notifies_once(client, sent_notifications):
    award(client, 4999, "k1")
    assert not sent_notifications
    award(client, 1, "k2")
    items = {i["title"]: i for i in badges(client)["items"]}
    assert items["Practicante"]["unlocked"] is True
    assert items["Practicante"]["code"] == "BADGE-TIER-2-PRACTICANTE"
    assert items["Practicante"]["awarded_at"] is not None
    assert [(n.type, n.payload["tier_name"]) for n in sent_notifications] == [("badge_awarded", "Practicante")]


def test_jumping_several_tiers_grants_all_badges_with_single_notification(client, sent_notifications):
    award(client, 10_000, "k1")
    award(client, 6000, "k2")
    unlocked = [i["title"] for i in badges(client)["items"] if i["unlocked"]]
    assert unlocked == ["Explorador", "Practicante", "Especialista", "Estratega"]
    assert [n.payload["tier_name"] for n in sent_notifications] == ["Especialista", "Estratega"]


def test_badges_are_kept_after_losing_points_and_not_renotified(client, sent_notifications):
    award(client, 5000, "k1")
    r = client.post(
        ADMIN,
        json={"target_user_ref": "u1", "points": -3000, "reason": "Corrección por error de carga"},
        headers=bearer("admin-1", ("admin",)),
    )
    assert r.status_code == 200
    award(client, 3000, "k2")
    assert badges(client)["items"][1]["unlocked"] is True
    assert len([n for n in sent_notifications if n.type == "badge_awarded"]) == 1
    body = client.get("/api/v1/gamification/points/me", headers=bearer("u1")).json()
    assert body["tier"]["name"] == "Practicante"


def test_duplicate_award_does_not_grant_or_notify_again(client, sent_notifications):
    award(client, 5000, "same")
    award(client, 5000, "same")
    assert len(sent_notifications) == 1


def test_badges_endpoint_requires_auth(client):
    assert client.get("/api/v1/gamification/badges/me").status_code == 401


def test_badge_references_its_origin_transaction(client, app_and_engine):
    from sqlalchemy import text

    result = award(client, 5000, "k1")
    _, engine = app_and_engine
    with engine.connect() as conn:
        origin = conn.execute(
            text("SELECT source_transaction_id FROM user_badges WHERE user_ref = 'u1'")
        ).scalar_one()
    assert origin == result["transaction_id"]


def test_notification_failure_never_reverts_points(client, monkeypatch):
    """Las notificaciones salen después del commit: si fallan, puntos e insignia se conservan."""
    from app.services.notifier import Notifier

    async def _boom(_notifications):
        raise RuntimeError("notifications caído")

    monkeypatch.setattr(Notifier, "send_all", _boom)
    client.post(
        AWARD,
        json={"user_ref": "u1", "points": 5000, "source": "other", "idempotency_key": "k1"},
        headers=INTERNAL_HEADERS,
    )
    assert client.get("/api/v1/gamification/points/me", headers=bearer("u1")).json()["total_points"] == 5000
    assert badges(client)["items"][1]["unlocked"] is True


def test_notifications_follow_the_shared_contract():
    """badge_awarded y streak_lost validan contra NotificationSendContract y llevan claves idempotentes."""
    from datetime import date

    from kronlearn_shared.contracts import NotificationSendContract
    from kronlearn_shared.contracts.testing import assert_matches_contract

    from app.services import notifier

    for item in (
        notifier.badge_awarded("u1", badge_code="BADGE-TIER-2-PRACTICANTE", tier_level=2, tier_name="Practicante"),
        notifier.streak_lost("u1", previous_streak=5, lost_on=date(2026, 12, 6)),
    ):
        payload = {
            "user_ref": item.user_ref,
            "type": item.type,
            "payload": item.payload,
            "idempotency_key": item.idempotency_key,
        }
        assert_matches_contract(NotificationSendContract, payload)
        assert item.to_contract().payload.message == item.payload["message"]
    assert notifier.badge_awarded("u1", badge_code="B2", tier_level=2, tier_name="P").idempotency_key == "badge:B2"
    assert notifier.streak_lost("u1", previous_streak=5, lost_on=date(2026, 12, 6)).idempotency_key == (
        "streak-lost:2026-12-06"
    )
