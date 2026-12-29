"""Router FastAPI reutilizable para la exportación y la supresión ARCO que orquesta learner-profile.

Cada servicio aporta solo lo que es suyo: cómo exportar y cómo borrar los datos de un usuario en sus
tablas. El router pone lo común, para que los servicios no lo dupliquen:

- ``GET  /internal/privacy/export/{user_ref}`` → ``{service, user_ref, exported_at, **datos}``
- ``DELETE /internal/privacy/erasure/{user_ref}`` → ``{service, deleted: {tabla: filas}}``

Ambos exigen ``X-API-KEY`` (``INTERNAL_API_KEYS``; nunca un JWT de usuario). La supresión se ejecuta en
una sola transacción (commit si termina, rollback si falla) y es idempotente: repetirla devuelve ceros.
Los registros de auditoría nombran al servicio que llamó y los conteos, nunca el ``user_ref``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, Path
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import Field

from kronlearn_shared.contracts.base import KronLearnBaseModel
from kronlearn_shared.security.api_key import verify_internal_caller
from kronlearn_shared.security.kroniam import _bearer_scheme, kroniam_config_from_env

logger = logging.getLogger("kronlearn.privacy")

MAX_USER_REF_LENGTH = 128


class PrivacyErasureResult(KronLearnBaseModel):
    """Resultado de la supresión en un servicio: filas borradas por tabla (ceros si no había datos)."""

    service: str
    deleted: dict[str, int] = Field(default_factory=dict)


def create_internal_privacy_router(
    *,
    service: str,
    get_db: Callable[..., Any],
    export_user_data: Callable[[Any, str], dict[str, Any]],
    erase_user_data: Callable[[Any, str], dict[str, int]],
    internal_keys_provider: Callable[[], Iterable[str | None] | str | None],
    kroniam_config_provider: Callable[[], dict[str, str | None] | None] | None = None,
    tags: list[str] | None = None,
) -> APIRouter:
    """Crea el router interno de privacidad de ``service``.

    ``export_user_data(db, user_ref)`` devuelve un dict serializable sin identidades de terceros.
    ``erase_user_data(db, user_ref)`` borra sin hacer commit y devuelve ``{tabla: filas_borradas}``.
    Acepta tanto cuentas de servicio/agente de KronIAM (``Authorization: Bearer``) como ``X-API-KEY``.
    """

    router = APIRouter(prefix="/internal/privacy", tags=tags or [f"{service}-privacy"])
    cfg_provider = kroniam_config_provider or kroniam_config_from_env

    def _caller(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    ) -> str:
        return verify_internal_caller(
            x_api_key=x_api_key,
            credentials=credentials,
            valid_keys=internal_keys_provider(),
            kroniam_config=cfg_provider(),
        )

    user_ref_path = Path(..., min_length=1, max_length=MAX_USER_REF_LENGTH)

    @router.get("/export/{user_ref}")
    def export_user(
        user_ref: str = user_ref_path,
        db: Any = Depends(get_db),
        caller: str = Depends(_caller),
    ) -> dict[str, Any]:
        data = export_user_data(db, user_ref)
        logger.info("privacy.export service=%s caller=%s", service, caller)
        return {
            "service": service,
            "user_ref": user_ref,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            **data,
        }

    @router.delete("/erasure/{user_ref}", response_model=PrivacyErasureResult)
    def erase_user(
        user_ref: str = user_ref_path,
        db: Any = Depends(get_db),
        caller: str = Depends(_caller),
    ) -> PrivacyErasureResult:
        try:
            deleted = {table: int(rows or 0) for table, rows in erase_user_data(db, user_ref).items()}
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("privacy.erasure.failed service=%s caller=%s", service, caller)
            raise
        logger.info("privacy.erasure service=%s caller=%s deleted=%s", service, caller, deleted)
        return PrivacyErasureResult(service=service, deleted=deleted)

    return router
