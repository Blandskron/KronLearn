"""Verificación estandarizada de JWT RS256 con caché en memoria."""

from functools import lru_cache
from pathlib import Path
from typing import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthUser(BaseModel):
    """Identidad normalizada extraída de un JWT RS256."""

    user_ref: str
    email: str | None = None
    username: str | None = None
    scopes: list[str] = Field(default_factory=list)
    raw_token: str | None = None

    def has_any_role(self, allowed: set[str] | tuple[str, ...] | list[str]) -> bool:
        normalized_allowed = {r.strip().lower() for r in allowed if r and r.strip()}
        user_roles = {s.strip().lower() for s in self.scopes if isinstance(s, str) and s.strip()}
        return bool(user_roles & normalized_allowed)


@lru_cache(maxsize=8)
def load_public_key_cached(public_key_path: str) -> str:
    """Lee y cachea la clave pública RSA desde disco."""
    path = Path(public_key_path)
    if not path.is_file():
        raise RuntimeError(f"Clave pública JWT no encontrada en: {public_key_path}")
    return path.read_text(encoding="utf-8")


def decode_rs256_token(token: str, public_key_pem: str, audience: str | None = None) -> AuthUser:
    """Decodifica y valida un JWT RS256, normalizando sub/user_id/uid."""
    try:
        decode_kwargs: dict = {"algorithms": ["RS256"]}
        if audience:
            decode_kwargs["audience"] = audience
        payload = jwt.decode(token, public_key_pem, **decode_kwargs)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    raw_user_ref = payload.get("sub") or payload.get("user_id") or payload.get("uid")
    if raw_user_ref is None or str(raw_user_ref).strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token no contiene identificador de usuario",
        )

    scopes = payload.get("scopes") or payload.get("groups") or payload.get("roles") or []
    if isinstance(scopes, str):
        scopes = [s for s in scopes.split() if s]

    return AuthUser(
        user_ref=str(raw_user_ref),
        email=payload.get("email") or payload.get("upn"),
        username=payload.get("username"),
        scopes=list(scopes),
        raw_token=token,
    )


def create_jwt_dependency(public_key_path: str | None = None, public_key_pem: str | None = None) -> Callable:
    """Fábrica de dependencia FastAPI para autenticar peticiones con Bearer JWT RS256."""

    def _get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    ) -> AuthUser:
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales Bearer requeridas",
                headers={"WWW-Authenticate": "Bearer"},
            )
        pem = public_key_pem or (load_public_key_cached(public_key_path) if public_key_path else None)
        if not pem:
            raise RuntimeError("Debe configurar public_key_path o public_key_pem")
        return decode_rs256_token(credentials.credentials, pem)

    return _get_current_user
