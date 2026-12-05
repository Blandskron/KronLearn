"""Métricas de gamificación: otorgados por source, duplicados, rechazos por tope y latencia del ranking."""

import pytest

from app.core.metrics import AWARDS, POINTS_AWARDED, RANKING_SECONDS
from conftest import LEVELS_KEY, bearer

AWARD = "/api/v1/gamification/points/add-internal"
LEVELS = {"X-API-KEY": LEVELS_KEY}


@pytest.fixture
def daily_cap(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "POINTS_DAILY_CAP_PER_ISSUER", 2000)


def _metric_value(text: str, line_prefix: str) -> float:
    for line in text.splitlines():
        if line.startswith(line_prefix + " "):
            return float(line.rsplit(" ", 1)[1])
    return 0.0


def test_awards_duplicates_and_points_are_counted(client):
    before_applied = AWARDS.value(issuer="levels", source="level_passed", outcome="applied")
    before_dup = AWARDS.value(issuer="levels", source="level_passed", outcome="duplicate")
    before_points = POINTS_AWARDED.value(issuer="levels", source="level_passed")
    body = {"user_ref": "m-1", "points": 40, "source": "level_passed", "idempotency_key": "metrics-1"}

    assert client.post(AWARD, json=body, headers=LEVELS).status_code == 200
    assert client.post(AWARD, json=body, headers=LEVELS).json()["duplicate"] is True

    assert AWARDS.value(issuer="levels", source="level_passed", outcome="applied") == before_applied + 1
    assert AWARDS.value(issuer="levels", source="level_passed", outcome="duplicate") == before_dup + 1
    assert POINTS_AWARDED.value(issuer="levels", source="level_passed") == before_points + 40

    text = client.get("/metrics").text
    assert "# TYPE kronlearn_gamification_awards_total counter" in text
    assert _metric_value(
        text, 'kronlearn_gamification_points_awarded_total{issuer="levels",source="level_passed"}'
    ) == before_points + 40
    assert "m-1" not in text  # nunca se etiqueta por usuario


def test_daily_cap_rejections_are_counted(daily_cap, client):
    before = AWARDS.value(issuer="levels", source="level_passed", outcome="daily_cap")
    body = {"user_ref": "m-2", "points": 2500, "source": "level_passed", "idempotency_key": "metrics-cap"}
    assert client.post(AWARD, json=body, headers=LEVELS).status_code == 429
    assert AWARDS.value(issuer="levels", source="level_passed", outcome="daily_cap") == before + 1


def test_ranking_latency_is_observed(client):
    before = RANKING_SECONDS.count(endpoint="ranking")
    assert client.get("/api/v1/gamification/ranking", headers=bearer("viewer")).status_code == 200
    assert RANKING_SECONDS.count(endpoint="ranking") == before + 1
