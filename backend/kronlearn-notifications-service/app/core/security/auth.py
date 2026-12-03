"""
Autenticación basada en JWT RS256 delegada a `kronlearn-shared`.

- get_current_user: valida el token JWT (rechazando refresh tokens) y retorna TokenUser.
- get_current_user_ref: retorna el identificador de usuario (`sub` o `user_id`).
- require_admin_scope: fuerza que el usuario tenga el rol/scope 'admin'.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from kronlearn_shared.security.jwt import decode_rs256_token, load_public_key_cached

from app.core.config import settings


class TokenUser(BaseModel):
    user_ref: str
    scopes: list[str] = []


bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> TokenUser:
    """Valida el JWT Bearer vía kronlearn-shared y retorna un TokenUser."""
    pem = load_public_key_cached(settings.JWT_PUBLIC_KEY_PATH)
    auth_user = decode_rs256_token(credentials.credentials, pem)
    return TokenUser(user_ref=auth_user.user_ref, scopes=auth_user.scopes)


def get_current_user_ref(user: TokenUser = Depends(get_current_user)) -> str:
    """Devuelve el identificador normalizado del usuario."""
    return user.user_ref


def require_admin_scope(user: TokenUser = Depends(get_current_user)) -> TokenUser:
    if not any(s.strip().lower() == "admin" for s in user.scopes):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin scope required")
    return user
