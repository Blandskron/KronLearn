"""
Autenticación basada en KronIAM (introspección RFC 7662) delegada a `kronlearn-shared`.

- get_current_user: valida el token Bearer mediante introspección RFC 7662 y retorna TokenUser.
- Falla cerrado (`503`) si faltan las credenciales de KronIAM.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from kronlearn_shared.security import introspect_kroniam_token

from app.core.config import get_settings


class TokenUser(BaseModel):
    user_ref: str
    scopes: list[str] = []
    organization: str | None = None


bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> TokenUser:
    """Valida el token Bearer con KronIAM (RFC 7662), fallando cerrado si falta configuración."""
    settings = get_settings()
    if not (settings.KRONIAM_SERVER_URL and settings.KRONIAM_API_CLIENT_ID and settings.KRONIAM_API_CLIENT_SECRET):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KronIAM no está configurado (faltan KRONIAM_SERVER_URL/CLIENT_ID/CLIENT_SECRET)",
        )
    auth_user = introspect_kroniam_token(
        credentials.credentials,
        server_url=settings.KRONIAM_SERVER_URL,
        client_id=settings.KRONIAM_API_CLIENT_ID,
        client_secret=settings.KRONIAM_API_CLIENT_SECRET,
        resource=settings.KRONIAM_RESOURCE,
        issuer=settings.KRONIAM_ISSUER or None,
        allowed_organizations=settings.KRONIAM_ALLOWED_ORGANIZATIONS,
        admin_subs=settings.KRONIAM_ADMIN_SUBS,
    )
    return TokenUser(user_ref=auth_user.user_ref, scopes=auth_user.scopes, organization=auth_user.organization)
