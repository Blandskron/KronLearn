"""Ayudas para pruebas de contrato entre servicios (solo para suites de pruebas).

``assert_matches_contract`` falla si un payload no valida contra el modelo compartido o si trae campos
que el modelo no declara: el proveedor los ignoraría en silencio y el consumidor creería que llegan.
"""

from typing import Any

from pydantic import BaseModel


def assert_matches_contract(model: type[BaseModel], payload: dict[str, Any]) -> BaseModel:
    unknown = set(payload) - set(model.model_fields)
    if unknown:
        raise AssertionError(f"{model.__name__} no declara los campos {sorted(unknown)}")
    instance = model.model_validate(payload)
    dumped = instance.model_dump(mode="json")
    differing = {k for k in payload if dumped.get(k) != payload[k]}
    if differing:
        raise AssertionError(f"{model.__name__} transforma los campos {sorted(differing)}: {payload} → {dumped}")
    return instance
