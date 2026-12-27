"""Otorgamiento de puntos hacia gamification: contrato compartido, idempotencia y fallos visibles."""

import asyncio
import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from kronlearn_shared.contracts import PointsAwardContract, gamification_url
from kronlearn_shared.contracts.testing import assert_matches_contract


@pytest.fixture
def levels_service(monkeypatch):
    monkeypatch.setenv("INTERNAL_API_KEYS", "other:x, levels:levels-secret")
    monkeypatch.setenv("GAMIFICATION_URL", "http://gamification:8002")
    from app.core.config import get_settings

    get_settings.cache_clear()
    from app.services.common import http_client
    from app.services.evaluation import LevelEvaluationService

    yield LevelEvaluationService
    asyncio.run(http_client.aclose())
    get_settings.cache_clear()


def _award(service, **overrides):
    kwargs = {
        "source": "level_passed",
        "source_ref": "lvl-1",
        "idempotency_key": "level-pass:lvl-1",
        **overrides,
    }
    return asyncio.run(service.award_points("u1", 50, "Nivel completado: Intro", **kwargs))


def test_award_sends_shared_contract_with_idempotency_and_own_key(levels_service):
    ok = MagicMock(status_code=200, content=b"{}")
    ok.json.return_value = {}
    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=ok)) as mock_post:
        _award(levels_service)

    url = mock_post.await_args.args[0]
    kwargs = mock_post.await_args.kwargs
    assert url == gamification_url("http://gamification:8002", "award")
    assert kwargs["headers"]["X-API-KEY"] == "levels:levels-secret"
    assert_matches_contract(PointsAwardContract, kwargs["json"])
    assert kwargs["json"] == {
        "schema_version": "1.0.0",
        "user_ref": "u1",
        "points": 50,
        "reason": "Nivel completado: Intro",
        "source": "level_passed",
        "source_ref": "lvl-1",
        "idempotency_key": "level-pass:lvl-1",
    }


def test_award_retries_transient_failures_and_logs_final_error(levels_service, caplog):
    down = MagicMock(status_code=503, text="down", content=b"")
    with patch("asyncio.sleep", new=AsyncMock()), patch(
        "httpx.AsyncClient.post", new=AsyncMock(return_value=down)
    ) as mock_post, caplog.at_level(logging.WARNING):
        _award(levels_service)
    assert mock_post.await_count == 3
    assert any("No se pudieron otorgar puntos (level-pass:lvl-1" in r.getMessage() for r in caplog.records)


def test_award_is_skipped_and_logged_without_internal_key(levels_service, monkeypatch, caplog):
    monkeypatch.setenv("INTERNAL_API_KEYS", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    with patch("httpx.AsyncClient.post", new=AsyncMock()) as mock_post, caplog.at_level(logging.WARNING):
        _award(levels_service)
    mock_post.assert_not_awaited()
    assert any("sin INTERNAL_API_KEYS" in r.getMessage() for r in caplog.records)
