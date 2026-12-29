"""Envío idempotente por (emisor, destinatario, clave) y tipos permitidos por emisor."""

import pytest

from app.tests.support import CHALLENGES_KEY, GAMIFICATION_KEY, LEVELS_KEY, PROFILE_KEY, UNPREFIXED_KEY


def _count(sessions) -> int:
    from sqlalchemy import func, select

    from app.models.notification import Notification

    with sessions() as db:
        return db.scalar(select(func.count()).select_from(Notification))


def test_repeating_the_same_key_returns_the_existing_notification(send, sessions):
    first = send("u1", idempotency_key="badge:B2")
    assert first.status_code == 201
    for _ in range(4):
        again = send("u1", payload={"message": "Otro texto"}, idempotency_key="badge:B2")
        assert again.status_code == 200
        assert again.json()["id"] == first.json()["id"]
        assert again.json()["payload"]["message"] == "Aviso de prueba"  # se conserva el original
    assert _count(sessions) == 1


def test_key_is_scoped_by_issuer_and_recipient(send, sessions):
    assert send("u1", idempotency_key="k1").status_code == 201
    assert send("u2", idempotency_key="k1").status_code == 201  # otro destinatario
    assert send("u1", "challenge_status", key=CHALLENGES_KEY, idempotency_key="k1").status_code == 201  # otro emisor
    assert send("u1").status_code == 201 and send("u1").status_code == 201  # sin clave no se deduplica
    assert _count(sessions) == 5


def test_issuer_is_recorded(send, sessions):
    from app.models.notification import Notification

    send("u1", key=GAMIFICATION_KEY)
    send("u1", "challenge_status", key=UNPREFIXED_KEY)
    with sessions() as db:
        assert sorted(n.issuer for n in db.query(Notification)) == ["gamification", "unknown"]


@pytest.mark.parametrize(
    ("key", "notif_type", "expected"),
    [
        (GAMIFICATION_KEY, "badge_awarded", 201),
        (GAMIFICATION_KEY, "challenge_received", 403),
        (CHALLENGES_KEY, "challenge_status", 201),
        (CHALLENGES_KEY, "streak_lost", 403),
        (PROFILE_KEY, "badge_awarded", 403),  # emisor identificado sin tipos permitidos
        (LEVELS_KEY, "certificate_review_requested", 201),
        (LEVELS_KEY, "certificate_review_decided", 201),
        (LEVELS_KEY, "badge_awarded", 403),
        (UNPREFIXED_KEY, "challenge_received", 201),  # sin prefijo: compatibilidad
    ],
)
def test_each_issuer_only_sends_its_types(send, key, notif_type, expected):
    r = send("u1", notif_type, key=key)
    assert r.status_code == expected, r.text
    if expected == 403:
        assert r.json()["error_code"] == "forbidden"


def test_kroniam_service_account_identifies_issuer_and_enforces_allowed_types(client, kroniam_mock, sessions):
    from app.models.notification import Notification

    svc_levels = kroniam_mock.issue_service_token("levels")
    headers = kroniam_mock.bearer_headers(svc_levels)
    ok = client.post(
        "/api/v1/notifications/send",
        json={
            "user_ref": "u-svc",
            "type": "certificate_review_requested",
            "payload": {"message": "Nueva solicitud"},
            "idempotency_key": "svc-notif-1",
        },
        headers=headers,
    )
    assert ok.status_code == 201, ok.text
    with sessions() as db:
        row = db.query(Notification).filter_by(user_ref="u-svc").one()
        assert row.issuer == "levels"

    forbidden = client.post(
        "/api/v1/notifications/send",
        json={"user_ref": "u-svc", "type": "badge_awarded", "payload": {"message": "No permitido"}},
        headers=headers,
    )
    assert forbidden.status_code == 403

    # Un token humano con rol service.levels no puede hacerse pasar por servicio en rutas internas.
    human_spoof = kroniam_mock.issue_token("human-1", roles=["service.levels"])
    spoof = client.post(
        "/api/v1/notifications/send",
        json={"user_ref": "u-svc", "type": "certificate_review_requested", "payload": {"message": "Spoof"}},
        headers=kroniam_mock.bearer_headers(human_spoof),
    )
    assert spoof.status_code == 401
