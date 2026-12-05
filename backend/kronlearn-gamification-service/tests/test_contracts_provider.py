"""Contrato del proveedor: gamification expone cada ruta del registro compartido con el método y los
modelos de ``kronlearn_shared.contracts``. Si alguien renombra una ruta o cambia un modelo de respuesta
o de entrada sin pasar por el contrato compartido, esta prueba falla en CI."""

import pytest
from fastapi.routing import APIRoute
from kronlearn_shared.contracts import (
    GAMIFICATION_ENDPOINTS,
    BadgesContract,
    GamificationErasureResultContract,
    GamificationExportContract,
    GamificationPreferencesContract,
    HiddenLeaderboardHandlesContract,
    LeaderboardEntryContract,
    PointsAwardContract,
    PointsAwardResultContract,
    PointsBalanceContract,
    StudyEventContract,
    StudyEventResultContract,
)
from kronlearn_shared.contracts.testing import assert_matches_contract

from conftest import LEVELS_KEY, bearer

RESPONSES = {
    "award": PointsAwardResultContract,
    "balance_me": PointsBalanceContract,
    "badges_me": BadgesContract,
    "study_event": StudyEventResultContract,
    "ranking": list[LeaderboardEntryContract],
    "ranking_me": LeaderboardEntryContract,
    "preferences_me": GamificationPreferencesContract,
    "hidden_handles": HiddenLeaderboardHandlesContract,
    "privacy_export": GamificationExportContract,
    "privacy_erase": GamificationErasureResultContract,
}
REQUESTS = {"award": PointsAwardContract, "study_event": StudyEventContract}


def _routes(app) -> dict[tuple[str, str], APIRoute]:
    return {(m, r.path): r for r in app.routes if isinstance(r, APIRoute) for m in r.methods}


def _body_model(route: APIRoute):
    params = route.dependant.body_params
    if not params:
        return None
    field = params[0]
    return getattr(field, "type_", None) or field.field_info.annotation


def test_registry_covers_every_contracted_endpoint():
    assert set(RESPONSES) == set(GAMIFICATION_ENDPOINTS)


@pytest.mark.parametrize("name", sorted(GAMIFICATION_ENDPOINTS))
def test_provider_exposes_registered_route_with_shared_models(app_and_engine, name):
    app, _ = app_and_engine
    method, path = GAMIFICATION_ENDPOINTS[name]
    route = _routes(app).get((method, path))
    assert route is not None, f"gamification no expone {method} {path} ({name})"
    assert route.response_model == RESPONSES[name], f"{name}: response_model {route.response_model}"
    if name in REQUESTS:
        assert _body_model(route) is REQUESTS[name], f"{name}: el cuerpo no usa {REQUESTS[name].__name__}"


def test_real_responses_match_shared_contracts_exactly(client):
    levels = {"X-API-KEY": LEVELS_KEY}
    award = client.post(
        GAMIFICATION_ENDPOINTS["award"][1],
        json={"user_ref": "contract-1", "points": 30, "source": "level_passed", "idempotency_key": "c-1"},
        headers=levels,
    )
    assert award.status_code == 200
    assert_matches_contract(PointsAwardResultContract, award.json())

    user = bearer("contract-1")
    assert_matches_contract(PointsBalanceContract, client.get(GAMIFICATION_ENDPOINTS["balance_me"][1], headers=user).json())
    assert_matches_contract(BadgesContract, client.get(GAMIFICATION_ENDPOINTS["badges_me"][1], headers=user).json())
    assert_matches_contract(LeaderboardEntryContract, client.get(GAMIFICATION_ENDPOINTS["ranking_me"][1], headers=user).json())
    for row in client.get(GAMIFICATION_ENDPOINTS["ranking"][1], headers=user).json():
        assert_matches_contract(LeaderboardEntryContract, row)
    assert_matches_contract(
        HiddenLeaderboardHandlesContract,
        client.get(GAMIFICATION_ENDPOINTS["hidden_handles"][1], headers=levels).json(),
    )
