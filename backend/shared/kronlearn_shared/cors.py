"""Configuración segura de CORS."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CORSConfig:
    allow_origins: list[str]
    allow_credentials: bool
    allow_methods: list[str]
    allow_headers: list[str]


def build_cors_config(raw_origins: str | list[str] | None, allow_credentials: bool = True) -> CORSConfig:
    """Construye configuración CORS rechazando wildcard '*' cuando allow_credentials=True."""
    if raw_origins is None:
        origins: list[str] = ["http://localhost:4200"]
    elif isinstance(raw_origins, str):
        origins = [o.strip() for o in raw_origins.split(",") if o.strip()]
    else:
        origins = [o.strip() for o in raw_origins if isinstance(o, str) and o.strip()]

    if not origins:
        origins = ["http://localhost:4200"]

    if allow_credentials and "*" in origins:
        raise ValueError("No se permite '*' en CORS allow_origins cuando allow_credentials=True")

    return CORSConfig(
        allow_origins=origins,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-KEY", "X-Trace-ID"],
    )
