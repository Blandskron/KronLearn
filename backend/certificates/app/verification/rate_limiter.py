"""Límite de consultas públicas de verificación por IP (proxy-aware).

Reutiliza ``kronlearn_shared.security.SlidingWindowRateLimiter`` (ventana deslizante, poda de claves y
``Retry-After``) en vez de mantener una copia propia; aquí solo se fijan los umbrales de este endpoint.
"""

from fastapi import Request

from kronlearn_shared.security import SlidingWindowRateLimiter


class PublicVerifyRateLimiter:
    """Adaptador con los umbrales de verificación pública (por defecto 60 consultas/minuto por IP)."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60, max_tracked_keys: int = 10000) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._limiter = SlidingWindowRateLimiter(max_buckets=max_tracked_keys)

    def check(self, client_key: str) -> None:
        self._limiter.check(client_key, limit=self.max_requests, window_seconds=self.window_seconds)

    def reset(self) -> None:
        self._limiter.reset()


verify_rate_limiter = PublicVerifyRateLimiter()


def enforce_verify_rate_limit(request: Request) -> None:
    verify_rate_limiter.check(SlidingWindowRateLimiter.extract_client_ip(request))
