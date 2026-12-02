"""
Autenticación basada en JWT (RS256 por defecto).

- get_current_user: valida el token JWT y retorna claims mínimos.
- get_current_user_ref: retorna el identificador de usuario (`sub` o `user_id`).
- require_admin_scope: fuerza que el usuario tenga el scope 'admin'.
"""

import jwt
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, Any
from pathlib import Path
from pydantic import BaseModel

from app.core.config import settings

# --------- Modelo ---------
class TokenUser(BaseModel):
    user_ref: str
    scopes: list[str] = []


# --------- Carga de claves ---------
_PUBLIC_KEY_CACHE: Optional[str] = None

def _load_public_key() -> str:
    path = Path(settings.JWT_PUBLIC_KEY_PATH)
    if not path.exists():
        raise RuntimeError(f"JWT public key not found at {path}")
    return path.read_text(encoding="utf-8")

def _get_public_key_cached() -> str:
    global _PUBLIC_KEY_CACHE
    if _PUBLIC_KEY_CACHE is None:
        _PUBLIC_KEY_CACHE = _load_public_key()
    return _PUBLIC_KEY_CACHE


# --------- Seguridad ---------
bearer_scheme = HTTPBearer(auto_error=True)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> TokenUser:
    """
    Valida el JWT Bearer y retorna un TokenUser.
    Soporta tokens con claim `sub` o `user_id`.
    """
    token = credentials.credentials
    try:
        claims: Dict[str, Any] = jwt.decode(
            token,
            _get_public_key_cached(),
            algorithms=[settings.JWT_ALG],
            options={"verify_aud": False},  # quitamos require sub
        )
    except jwt.PyJWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
        ) from e

    # --- Normalizar el identificador del usuario ---
    user_ref = claims.get("sub") or claims.get("user_id")
    if not user_ref:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT inválido: falta 'sub' o 'user_id'",
        )

    # --- Normalizar scopes ---
    scopes = claims.get("scopes") or claims.get("scope") or []
    if isinstance(scopes, str):
        scopes = scopes.split()

    return TokenUser(user_ref=str(user_ref), scopes=scopes)


def get_current_user_ref(user: TokenUser = Depends(get_current_user)) -> str:
    """
    Devuelve el identificador normalizado del usuario.
    """
    return user.user_ref


def require_admin_scope(user: TokenUser = Depends(get_current_user)) -> TokenUser:
    if "admin" not in user.scopes:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin scope required")
    return user
