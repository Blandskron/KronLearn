"""Contratos de gamificación, identidad del servicio emisor, errores estándar y reintentos del cliente HTTP."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from kronlearn_shared.contracts import (
    LeaderboardEntryContract,
    PointsAwardContract,
    PointsAwardResultContract,
)
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.observability import CorrelationIdMiddleware, install_error_handlers
from kronlearn_shared.security import APIKeyValidator, resolve_internal_api_key, service_name_of


def test_points_award_contract_validates_bounds_and_zero():
    award = PointsAwardContract(user_ref="u1", points=50, source="level_passed", idempotency_key="level-pass:l1")
    assert award.schema_version == "1.0.0"
    for bad in (0, 10_001, -10_001):
        with pytest.raises(ValidationError):
            PointsAwardContract(user_ref="u1", points=bad)
    with pytest.raises(ValidationError):
        PointsAwardContract(user_ref="u1", points=5, source="invented")


def test_award_result_keeps_deprecated_delta_points():
    result = PointsAwardResultContract(
        user_ref="u1", requested_delta=-50, applied_delta=-5, total_points=0, delta_points=-5
    )
    assert result.model_dump()["delta_points"] == result.applied_delta
    assert LeaderboardEntryContract(rank=1, handle="anon:x", total_points=3).is_me is False


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ("levels:s3cr3t", "levels"),
        ("Challenges:abc", "challenges"),
        ("plain-secret", "unknown"),
        ("levels:", "unknown"),
        (":secret", "unknown"),
        ("bad name:secret", "unknown"),
    ],
)
def test_service_name_of(entry, expected):
    assert service_name_of(entry) == expected


def test_validator_identifies_service_and_stays_backward_compatible():
    validator = APIKeyValidator("levels:k1, plain-k2")
    assert validator.verify_service("levels:k1") == "levels"
    assert validator.verify_service("plain-k2") == "unknown"
    assert validator.verify("levels:k1") == "levels:k1"
    with pytest.raises(HTTPException) as exc:
        validator.verify_service("k1")  # el secreto sin su prefijo no es una entrada válida
    assert exc.value.status_code == 403


def test_resolve_internal_api_key_priority():
    assert resolve_internal_api_key("a,levels:b,challenges:c", "challenges") == "challenges:c"
    assert resolve_internal_api_key("a,levels:b", "challenges") == "a"
    assert resolve_internal_api_key("", "levels", legacy_token="legacy") == "legacy"
    assert resolve_internal_api_key(None, "levels") == ""


def test_error_handlers_follow_error_response_and_keep_detail():
    app = FastAPI()
    install_error_handlers(app)
    app.add_middleware(CorrelationIdMiddleware)

    class Body(BaseModel):
        n: int

    @app.get("/forbidden")
    def forbidden():
        raise HTTPException(status_code=403, detail="Sin permiso")

    @app.post("/validate")
    def validate(body: Body):
        return body

    @app.get("/boom")
    def boom():
        raise RuntimeError("secreto interno")

    client = TestClient(app, raise_server_exceptions=False)
    r = client.get("/forbidden", headers={"X-Trace-ID": "trace-1"})
    assert r.status_code == 403
    assert r.json() == {"error_code": "forbidden", "message": "Sin permiso", "trace_id": "trace-1", "detail": "Sin permiso"}

    r = client.post("/validate", json={"n": "x"})
    assert r.status_code == 422
    assert r.json()["error_code"] == "validation_error"
    assert isinstance(r.json()["detail"], list)

    r = client.get("/boom")
    assert r.status_code == 500
    assert "secreto interno" not in r.text
    assert r.json()["error_code"] == "internal_error"


@pytest.mark.asyncio
async def test_post_json_retries_transient_errors_only_when_asked():
    transient = MagicMock(status_code=503, text="down", content=b"")
    ok = MagicMock(status_code=200, content=b"{}")
    ok.json.return_value = {"ok": True}

    client = InternalServiceClient()
    with patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=[transient, ok])) as mock_post:
        no_retry = await client.post_json("http://svc/x", {"a": 1}, default={})
    assert no_retry.ok is False and mock_post.await_count == 1

    with patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=[transient, httpx.ConnectError("x"), ok])) as mock_post:
        retried = await client.post_json("http://svc/x", {"a": 1}, default={}, retries=2, backoff_seconds=0)
    assert retried.ok is True and retried.data == {"ok": True} and mock_post.await_count == 3

    bad_request = MagicMock(status_code=422, text="bad", content=b"")
    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=bad_request)) as mock_post:
        final = await client.post_json("http://svc/x", {"a": 1}, default={}, retries=3, backoff_seconds=0)
    assert final.status_code == 422 and mock_post.await_count == 1
    await client.aclose()


# --- Ciclo 2: saldo con rango, insignias y eventos de estudio ---------------------------------------


def test_study_sources_exclude_adjustments_and_migration():
    from kronlearn_shared.contracts import STUDY_SOURCES

    assert STUDY_SOURCES == {"level_passed", "course_completed", "duel_result", "activity_completed"}
    assert "admin_adjustment" not in STUDY_SOURCES
    assert "migration" not in STUDY_SOURCES


def test_study_event_requires_timezone_aware_timestamp():
    from datetime import datetime, timezone

    import pytest
    from pydantic import ValidationError

    from kronlearn_shared.contracts import StudyEventContract

    ok = StudyEventContract(user_ref="u1", source="activity_completed", occurred_at=datetime(2026, 12, 4, tzinfo=timezone.utc))
    assert ok.schema_version == "1.0.0"
    with pytest.raises(ValidationError):
        StudyEventContract(user_ref="u1", source="activity_completed", occurred_at=datetime(2026, 12, 4))
    with pytest.raises(ValidationError):
        StudyEventContract(user_ref="u1", source="admin_adjustment")


def test_points_balance_is_backward_compatible_with_user_points_shape():
    from kronlearn_shared.contracts import PointsBalanceContract, TierContract

    tier = TierContract(level=1, code="explorador", name="Explorador", min_points=0)
    body = PointsBalanceContract(user_ref="u1", total_points=10, tier=tier, tier_progress=0.002).model_dump()
    assert body["user_ref"] == "u1" and body["total_points"] == 10
    assert body["next_tier"] is None and body["points_to_next_tier"] is None


# --- Ciclo 4: limitador común, DELETE en el cliente y contratos de privacidad -----------------------


def test_shared_rate_limiter_returns_429_with_retry_after():
    import pytest
    from fastapi import HTTPException

    from kronlearn_shared.security import SlidingWindowRateLimiter

    limiter = SlidingWindowRateLimiter()
    for _ in range(3):
        limiter.check("u1", limit=3, window_seconds=60)
    with pytest.raises(HTTPException) as exc:
        limiter.check("u1", limit=3, window_seconds=60)
    assert exc.value.status_code == 429
    assert int(exc.value.headers["Retry-After"]) >= 1
    limiter.check("u2", limit=3, window_seconds=60)  # otra clave no se ve afectada


def test_delete_json_sends_key_and_accepts_204():
    import asyncio

    import httpx

    from kronlearn_shared.http import InternalServiceClient

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"], seen["key"] = request.method, request.headers.get("X-API-KEY")
        return httpx.Response(204)

    client = InternalServiceClient()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    result = asyncio.run(client.delete_json("http://svc/internal/users/u1", api_key="profile:k", default={}))
    assert result.ok and result.status_code == 204 and result.data == {}
    assert seen == {"method": "DELETE", "key": "profile:k"}


def test_leaderboard_entry_hidden_defaults_to_false():
    from kronlearn_shared.contracts import GamificationPreferencesContract, LeaderboardEntryContract

    entry = LeaderboardEntryContract(rank=1, handle="anon:x", total_points=10)
    assert entry.hidden is False
    assert GamificationPreferencesContract().show_in_leaderboard is True


def test_post_does_not_retry_when_receiver_asks_for_a_long_wait():
    """Un 429 con Retry-After largo (tope diario) no se reintenta: evita ruido y rechazos repetidos."""
    import asyncio

    import httpx

    from kronlearn_shared.http import InternalServiceClient

    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(429, headers={"Retry-After": "3600"}, json={"error_code": "rate_limited"})

    client = InternalServiceClient()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    result = asyncio.run(client.post_json("http://svc/x", {"a": 1}, default={}, retries=2, backoff_seconds=0))
    assert not result.ok and result.status_code == 429 and result.retry_after == 3600
    assert len(calls) == 1
