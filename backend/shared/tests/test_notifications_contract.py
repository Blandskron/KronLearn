"""Contrato de notificaciones: validación del payload, privacidad, registro de rutas y envío."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from kronlearn_shared.contracts import (
    MAX_NOTIFICATION_PAYLOAD_BYTES,
    NOTIFICATION_TYPES,
    NOTIFICATIONS_ENDPOINTS,
    NotificationSendContract,
    notifications_url,
    sanitize_notification_payload,
)
from kronlearn_shared.contracts.testing import assert_matches_contract
from kronlearn_shared.http import InternalServiceClient, send_notification


def _send(**overrides) -> dict:
    base = {"user_ref": "u-1", "type": "badge_awarded", "payload": {"message": "¡Nuevo rango!", "tier_level": 2}}
    return {**base, **overrides}


def test_valid_payload_keeps_type_specific_fields():
    contract = assert_matches_contract(NotificationSendContract, _send())
    assert contract.payload.message == "¡Nuevo rango!"
    assert contract.model_dump(mode="json")["payload"]["tier_level"] == 2


@pytest.mark.parametrize(
    "overrides",
    [
        {"payload": {"tier_level": 2}},  # sin message
        {"payload": {"message": ""}},
        {"payload": {"message": "x" * 281}},
        {"payload": {"message": "ok", "blob": "x" * MAX_NOTIFICATION_PAYLOAD_BYTES}},
        {"payload": {"message": "ok", "from_user": "u-2"}},
        {"payload": {"message": "ok", "actor_ref": "u-2"}},
        {"payload": {"message": "ok", "reviewer_ref": "inst-1"}},
        {"user_ref": ""},
        {"user_ref": "u" * 129},
        {"type": "desconocido"},
        {"idempotency_key": ""},
        {"idempotency_key": "k" * 129},
    ],
)
def test_invalid_notifications_are_rejected(overrides):
    with pytest.raises(ValidationError):
        NotificationSendContract.model_validate(_send(**overrides))


def test_type_is_required():
    payload = _send()
    payload.pop("type")
    with pytest.raises(ValidationError):
        NotificationSendContract.model_validate(payload)


def test_sanitize_removes_third_party_refs_and_keeps_the_rest():
    legacy = {"challenge_id": "c1", "from_user": "u-2", "actor_ref": "u-3", "topic": "Redes"}
    assert sanitize_notification_payload(legacy) == {"challenge_id": "c1", "topic": "Redes"}
    assert sanitize_notification_payload(None) == {}


def test_registry_and_url_builder():
    assert {"badge_awarded", "streak_lost", "challenge_received", "challenge_status"} <= NOTIFICATION_TYPES
    for name, (method, path) in NOTIFICATIONS_ENDPOINTS.items():
        assert method in {"GET", "POST", "PATCH", "DELETE"}, name
        assert path.startswith("/api/v1/notifications/"), name
    assert notifications_url("http://notifications:8005/", "send") == "http://notifications:8005/api/v1/notifications/send"
    assert notifications_url("http://n", "privacy_export", user_ref="anon%3Ax") == (
        "http://n/api/v1/notifications/internal/privacy/export/anon%3Ax"
    )
    with pytest.raises(KeyError):
        notifications_url("http://n", "no-existe")


def test_send_notification_without_key_never_retries():
    response = MagicMock(status_code=503, content=b"", headers={})
    client = InternalServiceClient(timeout_seconds=1)
    notification = NotificationSendContract.model_validate(_send())
    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=response)) as mock_post:
        result = asyncio.run(send_notification(client, "http://n", notification, api_key="gamification:k"))
    assert result.ok is False
    assert mock_post.await_count == 1  # sin idempotency_key un reintento podría duplicar el aviso
    assert mock_post.call_args.args[0] == "http://n/api/v1/notifications/send"
    assert mock_post.call_args.kwargs["headers"]["X-API-KEY"] == "gamification:k"
    assert mock_post.call_args.kwargs["json"]["payload"] == {"message": "¡Nuevo rango!", "tier_level": 2}


def test_send_notification_with_key_retries_transient_errors():
    transient = MagicMock(status_code=503, content=b"", headers={})
    created = MagicMock(status_code=201, content=b"{}", headers={})
    created.json.return_value = {"id": 1}
    client = InternalServiceClient(timeout_seconds=1)
    notification = NotificationSendContract.model_validate(_send(idempotency_key="badge:B2"))
    with patch("httpx.AsyncClient.post", new=AsyncMock(side_effect=[transient, created])) as mock_post:
        result = asyncio.run(send_notification(client, "http://n", notification, api_key="gamification:k"))
    assert result.ok is True
    assert mock_post.await_count == 2
    assert mock_post.call_args.kwargs["json"]["idempotency_key"] == "badge:B2"


def test_issuer_policy_only_lists_known_types():
    from kronlearn_shared.contracts import NOTIFICATION_TYPES_BY_ISSUER

    assert NOTIFICATION_TYPES_BY_ISSUER["gamification"] == {"badge_awarded", "streak_lost"}
    assert NOTIFICATION_TYPES_BY_ISSUER["challenges"] == {"challenge_received", "challenge_status"}
    assert NOTIFICATION_TYPES_BY_ISSUER["levels"] == {"certificate_review_requested", "certificate_review_decided"}
    for types in NOTIFICATION_TYPES_BY_ISSUER.values():
        assert types <= NOTIFICATION_TYPES


def test_every_type_has_exactly_one_issuer_and_retired_types_are_rejected():
    from kronlearn_shared.contracts import NOTIFICATION_TYPES_BY_ISSUER, RETIRED_NOTIFICATION_TYPES

    owners = [t for types in NOTIFICATION_TYPES_BY_ISSUER.values() for t in types]
    assert sorted(owners) == sorted(NOTIFICATION_TYPES)  # sin tipos huérfanos ni compartidos
    assert not RETIRED_NOTIFICATION_TYPES & NOTIFICATION_TYPES
    for retired in RETIRED_NOTIFICATION_TYPES:
        with pytest.raises(ValidationError):
            NotificationSendContract.model_validate(_send(type=retired))
