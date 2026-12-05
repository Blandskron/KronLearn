"""Limitador de tasa compartido: ventana deslizante en memoria, proxy-aware y con poda de claves.

Es por proceso: con varias réplicas, cada una aplica su propio límite. Sirve para frenar abuso de un
mismo usuario o IP; un límite global exacto requeriría un almacén común (por ejemplo, Redis).
"""

import math
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Limita peticiones por clave (IP/usuario) en una ventana deslizante en segundos."""

    def __init__(self, max_buckets: int = 5000) -> None:
        self._buckets: dict[str, deque[float]] = {}
        self._lock = Lock()
        self._max_buckets = max_buckets

    @staticmethod
    def extract_client_ip(request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            first_hop = forwarded.split(",")[0].strip()
            if first_hop:
                return first_hop
        real_ip = request.headers.get("x-real-ip")
        if real_ip and real_ip.strip():
            return real_ip.strip()
        if request.client and request.client.host:
            return request.client.host
        return "unknown"

    def _prune_stale(self, now: float, window_seconds: int) -> None:
        if len(self._buckets) <= self._max_buckets:
            return
        cutoff = now - window_seconds
        stale_keys = [k for k, q in self._buckets.items() if not q or q[-1] < cutoff]
        for key in stale_keys:
            self._buckets.pop(key, None)

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Registra un acceso; lanza 429 con Retry-After si la clave superó ``limit`` en la ventana."""
        if limit <= 0 or window_seconds <= 0:
            return
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            self._prune_stale(now, window_seconds)
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(math.ceil(window_seconds - (now - bucket[0]))))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiadas solicitudes. Intenta nuevamente en unos segundos.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
