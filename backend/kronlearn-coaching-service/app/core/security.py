"""Autenticación JWT RS256 delegada a kronlearn_shared."""

from kronlearn_shared.security import AuthUser, create_jwt_dependency

from app.core.config import get_settings

# La ruta se resuelve en cada petición (no al importar): rotar la clave no exige reiniciar el proceso.
get_current_user = create_jwt_dependency(public_key_path_provider=lambda: get_settings().JWT_PUBLIC_KEY_PATH)

__all__ = ["AuthUser", "get_current_user"]
