"""API de lectura: orden, paginación, conteo, marcar leídas (idempotente) y propiedad."""

from datetime import datetime, timedelta, timezone


def _seed(sessions, user_ref: str, count: int, *, read: int = 0) -> None:
    from app.models.notification import Notification

    base = datetime(2026, 12, 1, tzinfo=timezone.utc)
    with sessions() as db:
        for i in range(count):
            db.add(
                Notification(
                    user_ref=user_ref,
                    type="system",
                    payload={"message": f"Aviso {i}"},
                    is_read=i < read,
                    created_at=base + timedelta(minutes=i),
                )
            )
        db.commit()


def test_pagination_newest_first_with_total_and_unread_count(client, bearer, sessions):
    _seed(sessions, "u1", 35, read=5)
    me = bearer("u1")
    page = client.get("/api/v1/notifications/me?limit=10&offset=0", headers=me).json()
    assert [n["payload"]["message"] for n in page["items"][:2]] == ["Aviso 34", "Aviso 33"]
    assert (page["total"], page["unread_count"], page["limit"], page["offset"]) == (35, 30, 10, 0)
    last = client.get("/api/v1/notifications/me?limit=10&offset=30", headers=me).json()
    assert len(last["items"]) == 5
    assert client.get("/api/v1/notifications/me?only_unread=true&limit=100", headers=me).json()["total"] == 30
    assert client.get("/api/v1/notifications/me/unread-count", headers=me).json() == {"unread_count": 30}
    assert client.get("/api/v1/notifications/me?limit=101", headers=me).status_code == 422


def test_mark_read_is_idempotent_and_keeps_first_read_at(client, bearer, send):
    notif_id = send("u1").json()["id"]
    me = bearer("u1")
    first = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=me).json()
    second = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=me).json()
    assert first["read_at"] is not None and second["read_at"] == first["read_at"]


def test_users_cannot_see_or_mark_notifications_of_others(client, bearer, send):
    notif_id = send("owner").json()["id"]
    intruder = bearer("intruder")
    assert client.get("/api/v1/notifications/me", headers=intruder).json()["total"] == 0
    r = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=intruder)
    assert r.status_code == 404 and r.json()["error_code"] == "not_found"
    assert client.patch("/api/v1/notifications/999999/read", headers=intruder).status_code == 404
    assert client.get("/api/v1/notifications/me/unread-count", headers=bearer("owner")).json() == {"unread_count": 1}


def test_mark_all_read_only_touches_my_unread(client, bearer, send, sessions):
    _seed(sessions, "u1", 4, read=1)
    send("u2")
    r = client.post("/api/v1/notifications/mark-all-read", headers=bearer("u1"))
    assert r.json() == {"updated": 3}
    assert client.post("/api/v1/notifications/mark-all-read", headers=bearer("u1")).json() == {"updated": 0}
    assert client.get("/api/v1/notifications/me/unread-count", headers=bearer("u2")).json() == {"unread_count": 1}


def test_jwt_is_required(client):
    assert client.get("/api/v1/notifications/me").status_code in (401, 403)
    assert client.get("/api/v1/notifications/me", headers={"Authorization": "Bearer no-es-un-jwt"}).status_code == 401
