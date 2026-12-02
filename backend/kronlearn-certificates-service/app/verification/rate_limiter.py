"""Rate limiter deslizante en memoria para endpoints públicos de verificación."""

import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request


class PublicVerifyRateLimiter:
    """Limita consultas por IP para mitigar enumeración masiva de códigos."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, client_key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[client_key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise HTTPException(
                    status_code=429,
                    detail="Demasiadas consultas de verificación. Intenta nuevamente en unos segundos.",
                )
            bucket.append(now)


verify_rate_limiter = PublicVerifyRateLimiter()


def enforce_verify_rate_limit(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    verify_rate_limiter.check(client_host)
