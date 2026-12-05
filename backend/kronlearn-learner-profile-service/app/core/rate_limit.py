"""Límites por usuario (ventana deslizante en memoria, por réplica) para operaciones costosas o sensibles."""

from fastapi import Depends
from kronlearn_shared.security import SlidingWindowRateLimiter

from app.core.config import get_settings
from app.core.security import AuthUser, get_current_user

limiter = SlidingWindowRateLimiter()


def limit_profile_init(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """`POST /profile/init` invoca al LLM: se limita por hora."""
    limiter.check(f"init:{user.user_ref}", limit=get_settings().RATE_LIMIT_PROFILE_INIT_PER_HOUR, window_seconds=3600)
    return user


def limit_profile_writes(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    limiter.check(f"write:{user.user_ref}", limit=get_settings().RATE_LIMIT_PROFILE_WRITES_PER_MINUTE, window_seconds=60)
    return user


def limit_export(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """La exportación consulta siete servicios: se limita por hora."""
    limiter.check(f"export:{user.user_ref}", limit=get_settings().RATE_LIMIT_EXPORT_PER_HOUR, window_seconds=3600)
    return user


def reset_rate_limits() -> None:
    limiter.reset()
