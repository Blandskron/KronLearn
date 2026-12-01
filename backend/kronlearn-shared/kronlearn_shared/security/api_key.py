"""Validación estricta de API Keys inter-servicio en tiempo constante."""

import hmac
from typing import Iterable

from fastapi import Header, HTTPException, status


class APIKeyValidator:
    """Valida el header X-API-KEY usando comparación en tiempo constante."""

    def __init__(self, valid_keys: Iterable[str | None]) -> None:
        self._keys = [k.strip() for k in valid_keys if isinstance(k, str) and k.strip()]

    def verify(self, provided_key: str | None) -> str:
        """Verifica que la clave proporcionada coincida con alguna clave configurada."""
        if not self._keys:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Autenticación inter-servicio no configurada",
            )
        if not provided_key or not provided_key.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="X-API-KEY requerida",
            )
        candidate = provided_key.strip()
        for valid in self._keys:
            if hmac.compare_digest(candidate, valid):
                return candidate
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="X-API-KEY inválida",
        )

    def as_dependency(self):
        """Retorna una dependencia FastAPI reutilizable."""

        def _dep(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
            return self.verify(x_api_key)

        return _dep
