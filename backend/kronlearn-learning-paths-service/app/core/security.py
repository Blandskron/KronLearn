"""Autenticación JWT RS256 y claves de servicio delegadas a kronlearn_shared."""

from collections.abc import Callable, Iterable

from fastapi import Header, HTTPException, status
from kronlearn_shared.security import APIKeyValidator, AuthUser, create_jwt_dependency

from app.core.config import get_settings

# La ruta se resuelve en cada petición: rotar la clave pública no exige reiniciar el proceso.
get_current_user = create_jwt_dependency(public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH)


def require_service(allowed: Callable[[], Iterable[str]]):
    """Dependencia: `X-API-KEY` válida de un servicio de `allowed` (identidad `servicio:secreto`).

    Los tokens heredados `IA_*_TOKEN` ya no se aceptan: cada servicio usa su entrada en INTERNAL_API_KEYS.
    """

    def _verify(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
        caller = APIKeyValidator(get_settings().INTERNAL_API_KEYS).verify_service(x_api_key)
        if caller not in set(allowed()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "service_forbidden", "message": f"El servicio {caller} no puede hacer esta operación"},
            )
        return caller

    return _verify


__all__ = ["AuthUser", "get_current_user", "require_service"]
