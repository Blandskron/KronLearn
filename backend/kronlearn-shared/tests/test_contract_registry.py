"""Registro de rutas de gamification y validación estricta de payloads de contrato."""

import pytest

from kronlearn_shared.contracts import GAMIFICATION_ENDPOINTS, PointsAwardContract, gamification_url
from kronlearn_shared.contracts.testing import assert_matches_contract


def test_gamification_url_joins_base_and_fills_path_params():
    assert gamification_url("http://gamification:8002/", "award") == (
        "http://gamification:8002/api/v1/gamification/points/add-internal"
    )
    assert gamification_url("http://g", "privacy_export", user_ref="anon%3Ax") == (
        "http://g/api/v1/gamification/internal/users/anon%3Ax/export"
    )
    with pytest.raises(KeyError):
        gamification_url("http://g", "no-existe")


def test_registry_entries_are_well_formed():
    for name, (method, path) in GAMIFICATION_ENDPOINTS.items():
        assert method in {"GET", "POST", "PUT", "DELETE"}, name
        assert path.startswith("/api/v1/gamification/"), name


def test_assert_matches_contract_rejects_unknown_or_coerced_fields():
    ok = {"user_ref": "u1", "points": 10, "source": "level_passed", "idempotency_key": "k"}
    assert assert_matches_contract(PointsAwardContract, ok).points == 10
    with pytest.raises(AssertionError, match="no declara"):
        assert_matches_contract(PointsAwardContract, {**ok, "bonus": 5})
    with pytest.raises(AssertionError, match="transforma"):
        assert_matches_contract(PointsAwardContract, {**ok, "points": "10"})
