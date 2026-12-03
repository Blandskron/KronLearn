"""Validación estricta de API Keys inter-servicio en tiempo constante."""

import hmac
from collections.abc import Callable, Iterable

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from kronlearn_shared.security.jwt import AuthUser, _bearer_scheme, decode_rs256_token, load_public_key_cached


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


def create_internal_or_admin_dependency(
    *,
    public_key_path_provider: Callable[[], str | None],
    valid_keys_provider: Callable[[], Iterable[str | None]],
    allowed_roles: tuple[str, ...] = ("admin", "instructor", "issuer"),
    public_key_pem_provider: Callable[[], str | None] | None = None,
) -> Callable:
    """Permite acceso a llamadas internas con X-API-KEY válida o JWT RS256 con rol privilegiado."""

    def _dep(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    ) -> AuthUser:
        valid_keys = [k.strip() for k in valid_keys_provider() if isinstance(k, str) and k.strip()]
        is_internal = bool(
            x_api_key and valid_keys and any(hmac.compare_digest(x_api_key.strip(), k) for k in valid_keys)
        )

        if credentials and credentials.credentials:
            pem = public_key_pem_provider() if public_key_pem_provider else None
            if not pem:
                pk_path = public_key_path_provider()
                if not pk_path:
                    if is_internal:
                        return AuthUser(user_ref="internal-service", scopes=["internal"])
                    raise RuntimeError("Debe configurar JWT_PUBLIC_KEY_PATH o JWT_PUBLIC_KEY")
                pem = load_public_key_cached(pk_path)
            try:
                user = decode_rs256_token(credentials.credentials, pem)
            except HTTPException:
                if is_internal:
                    return AuthUser(user_ref="internal-service", scopes=["internal"])
                raise
            if is_internal or user.has_any_role(allowed_roles):
                return user
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Se requieren privilegios de administrador o servicio interno",
            )

        if is_internal:
            return AuthUser(user_ref="internal-service", scopes=["internal"])

        if x_api_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="X-API-KEY inválida",
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales Bearer o X-API-KEY requeridas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _dep
