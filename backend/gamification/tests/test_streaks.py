"""Rachas persistentes derivadas de eventos de estudio (Ciclo 2)."""

from datetime import datetime, timezone

from conftest import INTERNAL_HEADERS, LEVELS_KEY, bearer

STREAK = "/api/v1/gamification/streak"
AWARD = "/api/v1/gamification/points/add-internal"


def study(client, user="u1", source="activity_completed", occurred_at=None, headers=INTERNAL_HEADERS):
    body = {"user_ref": user, "source": source, "source_ref": "act-1"}
    if occurred_at:
        body["occurred_at"] = occurred_at
    return client.post(f"{STREAK}/events", json=body, headers=headers)


def streak(client, user="u1", **headers):
    r = client.get(f"{STREAK}/me", headers={**bearer(user), **headers})
    assert r.status_code == 200, r.text
    return r.json()


def test_new_user_has_no_streak(client, clock):
    body = streak(client)
    assert body["current_streak"] == 0
    assert body["studied_today"] is False and body["at_risk"] is False
    assert body["timezone"] == "UTC"


def test_consecutive_days_build_the_streak_and_survive_restart(client, clock, app_and_engine):
    from fastapi.testclient import TestClient

    assert study(client).json()["current_streak"] == 1
    clock.advance(days=1)
    assert study(client).json()["current_streak"] == 2

    # Reinicio del proceso: un cliente nuevo sobre la misma base conserva la racha.
    app, _ = app_and_engine
    with TestClient(app) as restarted:
        body = streak(restarted)
    assert body["current_streak"] == 2
    assert body["longest_streak"] == 2
    assert body["studied_today"] is True
    assert body["active_dates"] == ["2026-12-01", "2026-12-02"]


def test_same_day_events_are_idempotent(client, clock):
    first = study(client).json()
    second = study(client).json()
    assert first["new_day"] is True and second["new_day"] is False
    assert second["current_streak"] == 1


def test_client_cannot_raise_streak_with_deprecated_checkin(client, clock):
    r = client.post(
        f"{STREAK}/checkin",
        json={"minutes_studied": 120, "daily_goal_minutes": 20, "use_freeze": True},
        headers=bearer("u1"),
    )
    assert r.status_code == 200
    assert r.json()["current_streak"] == 0
    assert "minutes_today" not in r.json()


def test_study_event_requires_internal_key(client, clock):
    assert study(client, headers={}).status_code == 401
    assert study(client, headers={"X-API-KEY": "wrong"}).status_code == 403
    assert streak(client)["current_streak"] == 0


def test_study_event_rejects_non_study_sources(client, clock):
    assert study(client, source="admin_adjustment").status_code == 422


def test_study_points_count_for_streak_but_admin_adjustments_do_not(client, clock):
    r = client.post(
        AWARD,
        json={"user_ref": "u1", "points": 10, "source": "level_passed", "idempotency_key": "lvl-1"},
        headers={"X-API-KEY": LEVELS_KEY},
    )
    assert r.status_code == 200
    assert streak(client)["current_streak"] == 1

    r = client.post(
        "/api/v1/gamification/points/add",
        json={"target_user_ref": "u2", "points": 50, "reason": "Corrección manual"},
        headers=bearer("admin-1", ("admin",)),
    )
    assert r.status_code == 200
    assert streak(client, "u2")["current_streak"] == 0


def test_duplicate_award_does_not_count_a_new_day(client, clock):
    payload = {"user_ref": "u1", "points": 10, "source": "level_passed", "idempotency_key": "lvl-1"}
    client.post(AWARD, json=payload, headers={"X-API-KEY": LEVELS_KEY})
    clock.advance(days=1)
    r = client.post(AWARD, json=payload, headers={"X-API-KEY": LEVELS_KEY})
    assert r.json()["duplicate"] is True
    body = streak(client)
    assert body["active_dates"] == ["2026-12-01"]
    assert body["at_risk"] is True


def test_missed_day_uses_freeze_and_keeps_streak(client, clock):
    study(client)
    clock.advance(days=1)
    study(client)
    clock.advance(days=2)  # falta el 3 de diciembre
    body = study(client).json()
    assert body["current_streak"] == 3
    assert streak(client)["freeze_available"] == 0


def test_missing_more_days_than_freezes_resets_and_notifies(client, clock, sent_notifications):
    for _ in range(4):
        study(client)
        clock.advance(days=1)
    clock.advance(days=2)  # dos días sin estudio, un solo protector
    assert streak(client)["current_streak"] == 0  # se muestra rota antes del siguiente evento
    body = study(client).json()
    assert body["current_streak"] == 1
    assert body["longest_streak"] == 4
    lost = [n for n in sent_notifications if n.type == "streak_lost"]
    assert len(lost) == 1 and lost[0].payload["previous_streak"] == 4


def test_short_streak_loss_is_not_notified(client, clock, sent_notifications):
    study(client)
    clock.advance(days=5)
    study(client)
    assert not [n for n in sent_notifications if n.type == "streak_lost"]


def test_freeze_is_earned_every_seven_days_up_to_the_cap(client, clock):
    for _ in range(14):
        study(client)
        clock.advance(days=1)
    clock.advance(days=-1)
    body = streak(client)
    assert body["current_streak"] == 14
    assert body["freeze_available"] == 2  # 1 inicial + 1 a los 7 días; a los 14 ya está en el tope


def test_late_event_from_previous_day_does_not_rewrite_streak(client, clock):
    study(client)
    clock.advance(days=1)
    study(client)
    late = study(client, occurred_at="2026-11-30T12:00:00Z").json()
    assert late["new_day"] is True
    assert late["current_streak"] == 2
    assert streak(client)["active_dates"] == ["2026-11-30", "2026-12-01", "2026-12-02"]


def test_local_day_follows_user_timezone(client, clock):
    put = client.put(f"{STREAK}/settings", json={"timezone": "America/Santiago"}, headers=bearer("u1"))
    assert put.status_code == 200 and put.json()["timezone"] == "America/Santiago"
    # 02:30 UTC del 2 de diciembre son las 23:30 del 1 de diciembre en Santiago (UTC-3 en verano).
    body = study(client, occurred_at="2026-12-02T02:30:00Z").json()
    assert body["study_date"] == "2026-12-01"


def test_local_day_handles_dst_change(client, clock):
    client.put(f"{STREAK}/settings", json={"timezone": "America/Santiago"}, headers=bearer("u1"))
    # El 5 de abril de 2026 a las 03:00 UTC Chile pasa de UTC-3 a UTC-4.
    assert study(client, occurred_at="2026-04-05T02:30:00Z").json()["study_date"] == "2026-04-04"
    assert study(client, occurred_at="2026-04-05T03:30:00Z").json()["study_date"] == "2026-04-04"
    assert study(client, occurred_at="2026-04-05T04:30:00Z").json()["study_date"] == "2026-04-05"


def test_timezone_header_is_adopted_once_and_invalid_values_are_ignored(client, clock):
    assert streak(client, **{"X-Timezone": "../../etc/passwd"})["timezone"] == "UTC"
    assert streak(client, **{"X-Timezone": "Not/AZone"})["timezone"] == "UTC"
    assert streak(client, **{"X-Timezone": "America/Bogota"})["timezone"] == "America/Bogota"
    # Una vez fijada, el header no la cambia; solo PUT /streak/settings.
    assert streak(client, **{"X-Timezone": "Europe/Madrid"})["timezone"] == "America/Bogota"


def test_settings_reject_invalid_timezone(client, clock):
    r = client.put(f"{STREAK}/settings", json={"timezone": "Mars/Olympus"}, headers=bearer("u1"))
    assert r.status_code == 422
    assert r.json()["error_code"] == "validation_error"


def test_study_event_requires_aware_timestamp(client, clock):
    assert study(client, occurred_at="2026-12-01T10:00:00").status_code == 422


def test_streak_endpoints_require_auth(client):
    assert client.get(f"{STREAK}/me").status_code == 401
    assert client.put(f"{STREAK}/settings", json={"timezone": "UTC"}).status_code == 401


def test_naive_datetime_never_reaches_the_service():
    """Guarda de contrato: el modelo compartido rechaza instantes sin zona horaria."""
    import pytest
    from kronlearn_shared.contracts import StudyEventContract
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        StudyEventContract(user_ref="u1", source="duel_result", occurred_at=datetime(2026, 1, 1))
    assert StudyEventContract(user_ref="u1", source="duel_result", occurred_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
