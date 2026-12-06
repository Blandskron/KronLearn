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
