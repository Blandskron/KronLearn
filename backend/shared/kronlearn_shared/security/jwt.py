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
    """Identidad normalizada extraída de KronIAM (introspección RFC 7662) o JWT RS256."""

    user_ref: str
    email: str | None = None
    username: str | None = None
    scopes: list[str] = Field(default_factory=list)
    organization: str | None = None
    issuer: str | None = None
    subject_type: str = "user"
    raw_token: str | None = None

    def has_any_role(self, allowed: set[str] | tuple[str, ...] | list[str]) -> bool:
        normalized_allowed = {r.strip().lower() for r in allowed if r and r.strip()}
        user_roles = {s.strip().lower() for s in self.scopes if isinstance(s, str) and s.strip()}
        return bool(user_roles & normalized_allowed)


@lru_cache(maxsize=16)
def _read_public_key_by_mtime(public_key_path: str, mtime_ns: int) -> str:
    return Path(public_key_path).read_text(encoding="utf-8")


def load_public_key_cached(public_key_path: str) -> str:
    """Lee y cachea la clave pública RSA desde disco, recargando automáticamente si cambia su mtime."""
    path = Path(public_key_path)
    if not path.is_file():
        raise RuntimeError(f"Clave pública JWT no encontrada en: {public_key_path}")
    return _read_public_key_by_mtime(str(path), path.stat().st_mtime_ns)


load_public_key_cached.cache_clear = _read_public_key_by_mtime.cache_clear  # type: ignore[attr-defined]


def _extract_scopes(payload: dict) -> list[str]:
    raw_sources = (
        payload.get("scopes"),
        payload.get("groups"),
        payload.get("roles"),
        payload.get("scope"),
        payload.get("role"),
    )
    seen: set[str] = set()
    normalized: list[str] = []
    for source in raw_sources:
        if not source:
            continue
        items = source.split() if isinstance(source, str) else list(source) if isinstance(source, (list, tuple, set)) else [str(source)]
        for item in items:
            cleaned = str(item).strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                normalized.append(cleaned)
    return normalized


def decode_rs256_token(
    token: str,
    public_key_pem: str,
    audience: str | None = None,
    issuer: str | None = None,
    leeway: int = 0,
    expected_token_type: str | None = "access",  # noqa: S107  # nosec B107 - tipo de token, no una contraseña
) -> AuthUser:
    """Decodifica y valida un JWT RS256, rechazando refresh tokens y normalizando claims."""
    try:
        decode_kwargs: dict = {"algorithms": ["RS256"]}
        if audience:
            decode_kwargs["audience"] = audience
        if issuer:
            decode_kwargs["issuer"] = issuer
        if leeway:
            decode_kwargs["leeway"] = leeway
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

    token_type = payload.get("token_type")
    if expected_token_type and token_type is not None and str(token_type).lower() != expected_token_type.lower():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tipo de token inválido para acceso",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_user_ref = payload.get("sub") or payload.get("user_id") or payload.get("uid")
    if raw_user_ref is None or str(raw_user_ref).strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token no contiene identificador de usuario",
        )

    return AuthUser(
        user_ref=str(raw_user_ref),
        email=payload.get("email") or payload.get("upn"),
        username=payload.get("username"),
        scopes=_extract_scopes(payload),
        raw_token=token,
    )


def create_jwt_dependency(
    public_key_path: str | None = None,
    public_key_pem: str | None = None,
    *,
    public_key_path_provider: Callable[[], str] | None = None,
    audience: str | None = None,
    issuer: str | None = None,
    leeway: int = 0,
    expected_token_type: str | None = "access",  # noqa: S107  # nosec B107 - tipo de token, no una contraseña
) -> Callable:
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
        resolved_path = public_key_path_provider() if public_key_path_provider is not None else public_key_path
        pem = public_key_pem or (load_public_key_cached(resolved_path) if resolved_path else None)
        if not pem:
            raise RuntimeError("Debe configurar public_key_path o public_key_pem")
        return decode_rs256_token(
            credentials.credentials,
            pem,
            audience=audience,
            issuer=issuer,
            leeway=leeway,
            expected_token_type=expected_token_type,
        )

    return _get_current_user
