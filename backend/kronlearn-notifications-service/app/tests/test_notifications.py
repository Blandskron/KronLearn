"""Flujo principal de KRONLEARN-NOTIFICATIONS-SERVICE (fixtures en conftest.py)."""

from kronlearn_shared.contracts import NotificationSendContract
from kronlearn_shared.contracts.testing import assert_matches_contract

from app.tests.support import CHALLENGES_KEY, LEGACY_IA_TOKEN, PROFILE_KEY

PRIVACY = "/api/v1/notifications/internal/privacy"


def test_send_list_read_and_health(client, bearer, send):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    body = {"user_ref": "user-44", "type": "badge_awarded", "payload": {"message": "hola"}}
    assert client.post("/api/v1/notifications/send", json=body).status_code == 401
    assert client.post("/api/v1/notifications/send", headers={"X-API-KEY": "wrong"}, json=body).status_code == 403
    # El token heredado IA_CHALLENGES_TOKEN ya no se acepta (solo INTERNAL_API_KEYS)
    assert send("user-44", "challenge_received", {"message": "Te retaron"}, key=LEGACY_IA_TOKEN).status_code == 403

    r_send = send("user-44", "challenge_received", {"message": "Te retaron", "challenge_id": "c1"}, key=CHALLENGES_KEY)
    assert r_send.status_code == 201, r_send.text
    notif_id = r_send.json()["id"]
    assert r_send.json()["read_at"] is None

    me = bearer("user-44")
    page = client.get("/api/v1/notifications/me", headers=me).json()
    assert page["total"] == 1 and page["unread_count"] == 1

    r_read = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=me)
    assert r_read.status_code == 200
    assert r_read.json()["is_read"] is True and r_read.json()["read_at"] is not None

    # Por defecto /me lista también las leídas; only_unread=true las filtra
    page = client.get("/api/v1/notifications/me", headers=me).json()
    assert page["total"] == 1 and page["unread_count"] == 0
    assert client.get("/api/v1/notifications/me?only_unread=true", headers=me).json()["total"] == 0


def test_gamification_types_follow_the_shared_contract(send):
    for notif_type, payload in (
        ("badge_awarded", {"message": "¡Alcanzaste el rango Practicante!", "badge_code": "BADGE-TIER-2-PRACTICANTE"}),
        ("streak_lost", {"message": "Tu racha de 5 días terminó.", "previous_streak": 5}),
    ):
        assert_matches_contract(NotificationSendContract, {"user_ref": "user-44", "type": notif_type, "payload": payload})
        r = send("user-44", notif_type, payload)
        assert r.status_code == 201, r.text
        assert r.json()["type"] == notif_type
        assert r.json()["payload"] == payload


def test_privacy_export_and_erasure(client, bearer, send):
    for notif_type in ("badge_awarded", "streak_lost"):
        assert send("user-44", notif_type).status_code == 201
    send("user-99")  # de otra persona: no se exporta ni se borra
    first_id = client.get("/api/v1/notifications/me", headers=bearer("user-44")).json()["items"][0]["id"]
    client.patch(f"/api/v1/notifications/{first_id}/read", headers=bearer("user-44"))

    # Solo INTERNAL_API_KEYS: el token IA_* heredado no da acceso a datos personales
    assert client.get(f"{PRIVACY}/export/user-44", headers={"X-API-KEY": LEGACY_IA_TOKEN}).status_code == 403

    internal = {"X-API-KEY": PROFILE_KEY}
    exported = client.get(f"{PRIVACY}/export/user-44", headers=internal).json()
    assert exported["service"] == "notifications"
    assert {n["type"] for n in exported["notifications"]} == {"badge_awarded", "streak_lost"}
    assert sum(1 for n in exported["notifications"] if n["read_at"]) == 1

    erased = client.delete(f"{PRIVACY}/erasure/user-44", headers=internal).json()
    assert erased == {"service": "notifications", "deleted": {"notifications": 2}}
    assert client.get("/api/v1/notifications/me", headers=bearer("user-44")).json()["total"] == 0
    assert client.get("/api/v1/notifications/me", headers=bearer("user-99")).json()["total"] == 1
