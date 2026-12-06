"""
Autenticación basada en JWT RS256 delegada a `kronlearn-shared`.

- get_current_user: valida el token JWT (rechazando refresh tokens) y retorna TokenUser.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from kronlearn_shared.security.jwt import decode_rs256_token, load_public_key_cached

from app.core.config import get_settings


class TokenUser(BaseModel):
    user_ref: str
    scopes: list[str] = []


bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> TokenUser:
    """Valida el JWT Bearer vía kronlearn-shared y retorna un TokenUser."""
    pem = load_public_key_cached(get_settings().JWT_PUBLIC_KEY_PATH)
    auth_user = decode_rs256_token(credentials.credentials, pem)
    return TokenUser(user_ref=auth_user.user_ref, scopes=auth_user.scopes)

