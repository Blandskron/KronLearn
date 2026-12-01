"""Autenticación JWT RS256 delegada a kronlearn_shared."""

from kronlearn_shared.security import AuthUser, create_jwt_dependency

from app.core.config import get_settings

settings = get_settings()
get_current_user = create_jwt_dependency(public_key_path=settings.JWT_PUBLIC_KEY_PATH)

__all__ = ["AuthUser", "get_current_user"]
