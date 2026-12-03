"""Rate limiter deslizante proxy-aware en memoria para endpoints públicos de verificación."""

import math
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request


class PublicVerifyRateLimiter:
    """Limita consultas por IP (proxy-aware) con poda de claves expiradas y Retry-After."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60, max_tracked_keys: int = 10000) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune_stale_keys(self, cutoff: float) -> None:
        stale = [k for k, dq in self._hits.items() if not dq or dq[-1] < cutoff]
        for k in stale:
            self._hits.pop(k, None)

    def check(self, client_key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            if len(self._hits) > self.max_tracked_keys:
                self._prune_stale_keys(cutoff)
            bucket = self._hits[client_key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Demasiadas consultas de verificación. Intenta nuevamente en unos segundos.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)


verify_rate_limiter = PublicVerifyRateLimiter()


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    return request.client.host if request.client else "unknown"


def enforce_verify_rate_limit(request: Request) -> None:
    verify_rate_limiter.check(_extract_client_ip(request))
