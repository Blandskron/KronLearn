"""Contrato compartido y privacidad: validación del envío y avisos sin user_ref de terceros."""

import pytest

from app.tests.support import GAMIFICATION_KEY, PROFILE_KEY

PRIVACY = "/api/v1/notifications/internal/privacy"


@pytest.mark.parametrize(
    ("user_ref", "notif_type", "payload"),
    [
        ("user-1", "badge_awarded", {"badge_code": "B1"}),  # sin message
        ("user-1", "badge_awarded", {"message": ""}),
        ("user-1", "badge_awarded", {"message": "x" * 281}),
        ("user-1", "badge_awarded", {"message": "ok", "blob": "x" * 5000}),
        ("user-1", "badge_awarded", {"message": "ok", "from_user": "user-2"}),
        ("user-1", "streak_lost", {"message": "ok", "actor_ref": "user-2"}),
        ("u" * 129, "badge_awarded", {"message": "ok"}),
        ("user-1", "tipo_inexistente", {"message": "ok"}),
        ("user-1", "system", {"message": "ok"}),  # tipo retirado en el contrato 2.0.0
        ("user-1", "certificate_review_decided", {"message": "ok", "reviewer_ref": "inst-1"}),
    ],
)
def test_send_rejects_payloads_outside_the_contract(send, user_ref, notif_type, payload):
    r = send(user_ref, notif_type, payload)
    assert r.status_code == 422
    assert r.json()["error_code"] == "validation_error"


def test_send_requires_type(client):
    r = client.post(
        "/api/v1/notifications/send",
        headers={"X-API-KEY": GAMIFICATION_KEY},
        json={"user_ref": "user-1", "payload": {"message": "ok"}},
    )
    assert r.status_code == 422


def test_legacy_payloads_never_expose_third_party_refs(client, bearer, sessions):
    """Avisos guardados antes del contrato 1.0.0 con user_ref del retador: se sanean al leer y al exportar."""
    from app.models.notification import Notification

    with sessions() as db:
        db.add_all(
            [
                Notification(
                    user_ref="user-b",
                    type="challenge_received",
                    payload={"challenge_id": "c1", "from_user": "user-a", "topic": "Redes", "message": ""},
                    is_read=False,
                ),
                Notification(
                    user_ref="user-b",
                    type="challenge_status",
                    payload={"challenge_id": "c1", "actor_ref": "user-a", "status": "accepted", "topic": "Redes"},
                    is_read=False,
                ),
            ]
        )
        db.commit()

    listed = client.get("/api/v1/notifications/me", headers=bearer("user-b")).json()["items"]
    assert len(listed) == 2
    exported = client.get(f"{PRIVACY}/export/user-b", headers={"X-API-KEY": PROFILE_KEY}).json()["notifications"]
    for payload in [n["payload"] for n in listed] + [n["payload"] for n in exported]:
        assert "user-a" not in payload.values()
        assert not {"from_user", "actor_ref"} & payload.keys()
        assert payload["challenge_id"] == "c1"


def test_endpoints_registry_matches_the_service_routes(app_and_engine):
    from kronlearn_shared.contracts import NOTIFICATIONS_ENDPOINTS

    app, _ = app_and_engine
    # Se usa el esquema OpenAPI (y no app.routes): FastAPI puede incluir los routers de forma diferida
    # y entonces app.routes no expone sus rutas; el esquema refleja siempre las rutas efectivas.
    schema_paths = app.openapi()["paths"]
    routes = {(m.upper(), path) for path, ops in schema_paths.items() for m in ops}
    for name, (method, path) in NOTIFICATIONS_ENDPOINTS.items():
        assert (method, path) in routes, name
    # Rutas retiradas en el Ciclo 2 (sin consumidores; /me/latest borraba datos en un GET)
    paths = set(schema_paths)
    assert not {"/api/v1/notifications/me/latest", "/api/v1/notifications/me/unread"} & paths
