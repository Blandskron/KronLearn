"""Contrato del proveedor: gamification expone cada ruta del registro compartido con el método y los
modelos de ``kronlearn_shared.contracts``. Si alguien renombra una ruta o cambia un modelo de respuesta
o de entrada sin pasar por el contrato compartido, esta prueba falla en CI."""

import pytest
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


def _ref_name(schema: dict) -> str | None:
    ref = schema.get("$ref", "")
    return ref.rsplit("/", 1)[-1] or None


def _model_name(annotation) -> str:
    """Nombre del esquema OpenAPI que FastAPI genera para un modelo o ``list[modelo]``."""
    args = getattr(annotation, "__args__", None)
    return f"list[{args[0].__name__}]" if args else annotation.__name__


def _schema_name(schema: dict) -> str | None:
    if schema.get("type") == "array":
        return f"list[{_ref_name(schema.get('items', {}))}]"
    return _ref_name(schema)


def _operation(app, method: str, path: str) -> dict | None:
    # Se usa el esquema OpenAPI (y no app.routes) porque FastAPI puede incluir los routers de forma
    # diferida; el esquema refleja siempre las rutas y modelos efectivos.
    return app.openapi().get("paths", {}).get(path, {}).get(method.lower())


def test_registry_covers_every_contracted_endpoint():
    assert set(RESPONSES) == set(GAMIFICATION_ENDPOINTS)


@pytest.mark.parametrize("name", sorted(GAMIFICATION_ENDPOINTS))
def test_provider_exposes_registered_route_with_shared_models(app_and_engine, name):
    app, _ = app_and_engine
    method, path = GAMIFICATION_ENDPOINTS[name]
    operation = _operation(app, method, path)
    assert operation is not None, f"gamification no expone {method} {path} ({name})"
    response = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert _schema_name(response) == _model_name(RESPONSES[name]), f"{name}: responde {response}"
    if name in REQUESTS:
        body = operation["requestBody"]["content"]["application/json"]["schema"]
        assert _ref_name(body) == REQUESTS[name].__name__, f"{name}: el cuerpo es {body}"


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
