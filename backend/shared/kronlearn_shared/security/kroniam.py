"""Verificación de tokens opacos de KronIAM vía introspección OAuth 2.0 (RFC 7662).

Reglas del contrato de KronIAM:
- Los tokens de acceso son opacos: nunca se decodifican como JWT.
- Cada API verifica el token contra ``introspection_endpoint`` descubierto en
  ``<KRONIAM_SERVER_URL>/.well-known/openid-configuration``, autenticándose con
  un cliente confidencial de tipo ``api``.
- La respuesta puede cachearse como máximo 60 segundos y nunca más allá de ``exp``.
- ``sub`` (UUID) es la clave estable de la persona; nunca el correo.
- Los roles son válidos únicamente dentro de la ``organization`` que acompaña al token:
  nunca conceden privilegios globales si la organización no está autorizada.
- Los privilegios globales de aplicación se asignan explícitamente por ``sub`` (``KRONIAM_ADMIN_SUBS``).
- ``subject_type`` (``service`` / ``agent``) se distingue de las cuentas humanas para no mezclar
  identidades de máquina con estudiantes.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import threading
import time
from collections.abc import Callable, Iterable
from typing import Any

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthUser(BaseModel):
    """Identidad normalizada extraída de KronIAM (introspección RFC 7662)."""

    user_ref: str
    email: str | None = None
    username: str | None = None
    scopes: list[str] = Field(default_factory=list)
    organization: str | None = None
    issuer: str | None = None
    subject_type: str = "user"
    raw_token: str | None = None

    def has_any_role(self, allowed: set[str] | tuple[str, ...] | list[str]) -> bool:
        normalized_allowed = {r.strip().lower() for r in allowed if r and r.strip()}
        user_roles = {s.strip().lower() for s in self.scopes if isinstance(s, str) and s.strip()}
        return bool(user_roles & normalized_allowed)

    @property
    def is_machine_subject(self) -> bool:
        """Indica si el token pertenece a una cuenta de servicio o agente (no a una persona)."""
        return self.subject_type.strip().lower() in SERVICE_SUBJECT_TYPES


# Tope del contrato de KronIAM (60 s como máximo).
MAX_INTROSPECTION_CACHE_SECONDS = 60.0
DEFAULT_HTTP_TIMEOUT_SECONDS = 10.0
# Tipos de sujeto no humanos según el contrato de KronIAM 1.1.0 (ADR-27).
SERVICE_SUBJECT_TYPES = frozenset({"service", "agent"})
# Prefijo canónico de roles de identidad de servicio en kroniam/app.toml (ej. service.levels, service.ops).
SERVICE_ROLE_PREFIX = "service."
SERVICE_TOKEN_SAFETY_MARGIN_SECONDS = 30.0
_SERVICE_NAME_MAX_LEN = 64

_cache_lock = threading.Lock()
_discovery_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_introspection_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_service_token_cache: dict[str, tuple[float, str]] = {}


def clear_kroniam_caches() -> None:
    """Limpia las cachés en memoria de descubrimiento, introspección y tokens de servicio (útil en tests)."""
    with _cache_lock:
        _discovery_cache.clear()
        _introspection_cache.clear()
        _service_token_cache.clear()


def kroniam_config_from_env() -> dict[str, str | None]:
    """Lee la configuración estándar de introspección KronIAM desde variables de entorno."""
    issuer = os.getenv("KRONIAM_ISSUER", "").strip()
    resource = os.getenv("KRONIAM_RESOURCE", "").strip()
    return {
        "server_url": os.getenv("KRONIAM_SERVER_URL", "").strip(),
        "client_id": os.getenv("KRONIAM_API_CLIENT_ID", "").strip(),
        "client_secret": os.getenv("KRONIAM_API_CLIENT_SECRET", "").strip(),
        "resource": resource or None,
        "issuer": issuer or None,
        "allowed_organizations": os.getenv("KRONIAM_ALLOWED_ORGANIZATIONS", "").strip(),
        "admin_subs": os.getenv("KRONIAM_ADMIN_SUBS", "").strip(),
    }


def is_kroniam_introspection_configured(cfg: dict[str, str | None] | None) -> bool:
    """Indica si existen credenciales completas para introspectar tokens contra KronIAM."""
    if not cfg:
        return False
    return bool(
        str(cfg.get("server_url") or "").strip()
        and str(cfg.get("client_id") or "").strip()
        and str(cfg.get("client_secret") or "").strip()
    )


def extract_service_identity(user: AuthUser) -> str | None:
    """Extrae el nombre de servicio de un token ``service``/``agent`` mediante su rol ``service.<nombre>``.

    Exige mínimo privilegio: exactamente un rol con prefijo ``service.``; si faltan o hay varios
    distintos, devuelve ``None`` para que el receptor rechace con ``403``.
    """
    if not user.is_machine_subject:
        return None
    identities: set[str] = set()
    for raw_role in user.scopes:
        if not isinstance(raw_role, str):
            continue
        cleaned = raw_role.strip().lower()
        if not cleaned.startswith(SERVICE_ROLE_PREFIX):
            continue
        name = cleaned[len(SERVICE_ROLE_PREFIX) :]
        if not name or len(name) > _SERVICE_NAME_MAX_LEN:
            continue
        if not all(ch.isalnum() or ch in "-_" for ch in name):
            continue
        identities.add(name)
    if len(identities) != 1:
        return None
    return next(iter(identities))


def _parse_csv_set(raw: Iterable[str] | str | None) -> frozenset[str]:
    if raw is None:
        return frozenset()
    items = raw.split(",") if isinstance(raw, str) else raw
    return frozenset(str(v).strip() for v in items if str(v).strip())


def _normalize_resource(resource: str | None) -> str | None:
    if not resource:
        return None
    cleaned = resource.strip().rstrip("/")
    return cleaned.lower() if cleaned else None


def _get_oidc_metadata(
    server_url: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    normalized = server_url.strip().rstrip("/")
    now = time.time()
    with _cache_lock:
        cached = _discovery_cache.get(normalized)
        if cached and cached[0] > now:
            return cached[1]

    discovery_url = f"{normalized}/.well-known/openid-configuration"
    try:
        response = httpx.get(discovery_url, timeout=timeout)
        response.raise_for_status()
        metadata: dict[str, Any] = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.error("Error consultando descubrimiento OIDC en %s: %s", discovery_url, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio de autenticación KronIAM no disponible",
        ) from exc

    # Cacheamos el descubrimiento 5 minutos para no repetir la consulta en cada arranque.
    with _cache_lock:
        _discovery_cache[normalized] = (now + 300.0, metadata)
    return metadata


def _get_introspection_endpoint(
    server_url: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> str:
    metadata = _get_oidc_metadata(server_url, timeout=timeout)
    endpoint = metadata.get("introspection_endpoint")
    if not isinstance(endpoint, str) or not endpoint.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Metadatos OIDC de KronIAM sin introspection_endpoint",
        )
    return endpoint.strip()


def _get_token_endpoint(
    server_url: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> str:
    metadata = _get_oidc_metadata(server_url, timeout=timeout)
    endpoint = metadata.get("token_endpoint")
    if not isinstance(endpoint, str) or not endpoint.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Metadatos OIDC de KronIAM sin token_endpoint",
        )
    return endpoint.strip()


class ServiceTokenProvider:
    """Obtiene y cachea tokens OAuth 2.0 ``client_credentials`` de una cuenta de servicio en KronIAM 1.1.0.

    Contrato de KronIAM (ADR-27):
    - ``resource`` es obligatorio y fija la audiencia del token emitido.
    - Los tokens duran ~10 minutos sin refresh token; al acercarse su expiración se pide uno nuevo.
    - La caché incluye la huella SHA-256 del secreto para reflejar rotaciones sin reiniciar el proceso.
    """

    def __init__(
        self,
        *,
        server_url_provider: Callable[[], str],
        client_id_provider: Callable[[], str],
        client_secret_provider: Callable[[], str],
        resource_provider: Callable[[], str],
        timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
        safety_margin_seconds: float = SERVICE_TOKEN_SAFETY_MARGIN_SECONDS,
    ) -> None:
        self._server_url_provider = server_url_provider
        self._client_id_provider = client_id_provider
        self._client_secret_provider = client_secret_provider
        self._resource_provider = resource_provider
        self._timeout = timeout
        self._safety_margin = max(0.0, safety_margin_seconds)

    @classmethod
    def from_env(cls, *, prefix: str = "KRONIAM_SERVICE") -> ServiceTokenProvider:
        """Crea un proveedor que lee ``<prefix>_CLIENT_ID`` / ``<prefix>_CLIENT_SECRET`` en cada consulta."""
        clean_prefix = prefix.strip().rstrip("_")
        return cls(
            server_url_provider=lambda: os.getenv("KRONIAM_SERVER_URL", "").strip(),
            client_id_provider=lambda: os.getenv(f"{clean_prefix}_CLIENT_ID", "").strip(),
            client_secret_provider=lambda: os.getenv(f"{clean_prefix}_CLIENT_SECRET", "").strip(),
            resource_provider=lambda: os.getenv("KRONIAM_RESOURCE", "").strip(),
        )

    def _resolved(self) -> tuple[str, str, str, str]:
        return (
            self._server_url_provider().strip().rstrip("/"),
            self._client_id_provider().strip(),
            self._client_secret_provider().strip(),
            self._resource_provider().strip(),
        )

    def is_configured(self) -> bool:
        server_url, client_id, client_secret, resource = self._resolved()
        return bool(server_url and client_id and client_secret and resource)

    @staticmethod
    def _token_cache_key(server_url: str, client_id: str, client_secret: str, resource: str) -> str:
        secret_fp = hashlib.sha256(client_secret.encode("utf-8")).hexdigest()[:16]
        return f"{server_url}|{client_id}|{resource}|{secret_fp}"

    def get_token(self, *, raise_on_error: bool = False) -> str | None:
        """Devuelve un token opaco vigente de servicio o ``None`` si no está configurado (o falla)."""
        server_url, client_id, client_secret, resource = self._resolved()
        if not (server_url and client_id and client_secret and resource):
            return None

        key = self._token_cache_key(server_url, client_id, client_secret, resource)
        now = time.time()
        with _cache_lock:
            cached = _service_token_cache.get(key)
            if cached and cached[0] > now:
                return cached[1]

        try:
            endpoint = _get_token_endpoint(server_url, timeout=self._timeout)
            response = httpx.post(
                endpoint,
                data={"grant_type": "client_credentials", "resource": resource},
                auth=(client_id, client_secret),
                timeout=self._timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (HTTPException, httpx.HTTPError, ValueError) as exc:
            logger.warning(
                "Error obteniendo token client_credentials para cliente %s en %s: %s",
                client_id,
                server_url,
                exc,
            )
            if raise_on_error:
                raise RuntimeError("No se pudo obtener token de servicio en KronIAM") from exc
            return None

        token = str(payload.get("access_token") or "").strip() if isinstance(payload, dict) else ""
        if not token:
            logger.warning("Respuesta client_credentials de KronIAM sin access_token para cliente %s", client_id)
            if raise_on_error:
                raise RuntimeError("Respuesta de KronIAM sin access_token")
            return None

        raw_expires = payload.get("expires_in", 600)
        try:
            expires_in = max(0.0, float(raw_expires))
        except (TypeError, ValueError):
            expires_in = 600.0
        usable_ttl = max(0.0, min(expires_in - self._safety_margin, expires_in * 0.9))
        if usable_ttl > 0.0:
            with _cache_lock:
                _service_token_cache[key] = (time.time() + usable_ttl, token)
        return token

    async def aget_token(self, *, raise_on_error: bool = False) -> str | None:
        """Versión asíncrona sin bloquear el event loop."""
        return await asyncio.to_thread(self.get_token, raise_on_error=raise_on_error)


def _cache_key(server_url: str, client_id: str, token: str) -> str:
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return f"{server_url.strip().rstrip('/')}|{client_id.strip()}|{digest}"


def _extract_roles(payload: dict[str, Any]) -> list[str]:
    raw_roles = payload.get("roles")
    if not raw_roles:
        return []
    items = (
        raw_roles.split()
        if isinstance(raw_roles, str)
        else list(raw_roles)
        if isinstance(raw_roles, (list, tuple, set))
        else [str(raw_roles)]
    )
    seen: set[str] = set()
    normalized: list[str] = []
    for item in items:
        cleaned = str(item).strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)
    return normalized


def _audience_matches(payload: dict[str, Any], expected_resource: str | None) -> bool:
    if not expected_resource:
        return True
    raw_aud = payload.get("aud")
    if raw_aud is None:
        return False
    aud_values = (
        [raw_aud]
        if isinstance(raw_aud, str)
        else list(raw_aud)
        if isinstance(raw_aud, (list, tuple, set))
        else []
    )
    expected_norm = _normalize_resource(expected_resource)
    return any(_normalize_resource(str(a)) == expected_norm for a in aud_values if a)


def _resolve_effective_roles(
    payload: dict[str, Any],
    *,
    sub: str,
    organization: str | None,
    allowed_organizations: frozenset[str],
    admin_subs: frozenset[str],
) -> list[str]:
    """Aplica el contrato de KronIAM: los roles solo valen dentro de una organización autorizada.

    Los privilegios globales de la aplicación se asignan por ``sub`` (``admin_subs``).
    """
    roles: list[str] = []
    if organization and (not allowed_organizations or organization in allowed_organizations):
        roles = _extract_roles(payload)

    if admin_subs and sub in admin_subs and "admin" not in {r.lower() for r in roles}:
        roles.append("admin")
    return roles


def introspect_kroniam_token(
    token: str,
    *,
    server_url: str,
    client_id: str,
    client_secret: str,
    resource: str | None = None,
    issuer: str | None = None,
    allowed_organizations: Iterable[str] | str | None = None,
    admin_subs: Iterable[str] | str | None = None,
    allow_service_subjects: bool = False,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> AuthUser:
    """Valida un token opaco de KronIAM mediante introspección RFC 7662 y devuelve ``AuthUser``."""
    challenge = {"WWW-Authenticate": 'Bearer error="invalid_token"'}
    if not server_url.strip() or not client_id.strip() or not client_secret.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KronIAM no está configurado en el servicio",
        )

    key = _cache_key(server_url, client_id, token)
    now = time.time()
    data: dict[str, Any] | None = None

    with _cache_lock:
        cached = _introspection_cache.get(key)
        if cached and cached[0] > now:
            data = cached[1]

    if data is None:
        endpoint = _get_introspection_endpoint(server_url, timeout=timeout)
        try:
            response = httpx.post(
                endpoint,
                data={"token": token},
                auth=(client_id, client_secret),
                timeout=timeout,
            )
            if response.status_code == status.HTTP_401_UNAUTHORIZED:
                logger.error("Credenciales de cliente API rechazadas por KronIAM al introspectar")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Credenciales de introspección KronIAM rechazadas",
                )
            response.raise_for_status()
            data = response.json()
        except HTTPException:
            raise
        except (httpx.HTTPError, ValueError) as exc:
            logger.error("Error consultando introspección en %s: %s", endpoint, exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No se pudo verificar el token con KronIAM",
            ) from exc

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers=challenge,
            )

        if data.get("active") is True:
            exp = data.get("exp")
            ttl_until = now + MAX_INTROSPECTION_CACHE_SECONDS
            if isinstance(exp, (int, float)):
                ttl_until = min(ttl_until, float(exp))
            if ttl_until > now:
                with _cache_lock:
                    _introspection_cache[key] = (ttl_until, data)

    if data.get("active") is not True:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado o inválido",
            headers=challenge,
        )

    token_type = data.get("token_type")
    if token_type is not None and str(token_type).strip().lower() == "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tipo de token inválido para acceso",
            headers=challenge,
        )

    exp_value = data.get("exp")
    if isinstance(exp_value, (int, float)) and float(exp_value) <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers=challenge,
        )

    if issuer:
        token_iss = data.get("iss")
        if not token_iss or str(token_iss).rstrip("/") != issuer.strip().rstrip("/"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Emisor del token no coincide con KronIAM",
                headers=challenge,
            )

    if not _audience_matches(data, resource):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token no válido para esta API",
            headers=challenge,
        )

    raw_sub = data.get("sub")
    if raw_sub is None or str(raw_sub).strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token no contiene identificador de usuario (sub)",
            headers=challenge,
        )

    subject_type = str(data.get("subject_type") or "user").strip().lower()
    if not allow_service_subjects and subject_type in {"service", "agent"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Los tokens de servicio o agente no pueden acceder a rutas de usuario",
            headers=challenge,
        )

    sub = str(raw_sub).strip()
    raw_org = data.get("organization")
    organization = str(raw_org).strip() if raw_org and str(raw_org).strip() else None

    roles = _resolve_effective_roles(
        data,
        sub=sub,
        organization=organization,
        allowed_organizations=_parse_csv_set(allowed_organizations),
        admin_subs=_parse_csv_set(admin_subs),
    )

    return AuthUser(
        user_ref=sub,
        email=data.get("email"),
        username=data.get("username") or data.get("name"),
        scopes=roles,
        organization=organization,
        issuer=str(data["iss"]) if data.get("iss") else issuer,
        subject_type=subject_type,
        raw_token=token,
    )


def create_kroniam_dependency(
    *,
    server_url_provider: Callable[[], str],
    client_id_provider: Callable[[], str],
    client_secret_provider: Callable[[], str],
    resource_provider: Callable[[], str | None] | None = None,
    issuer_provider: Callable[[], str | None] | None = None,
    allowed_organizations_provider: Callable[[], Iterable[str] | str | None] | None = None,
    admin_subs_provider: Callable[[], Iterable[str] | str | None] | None = None,
    allow_service_subjects: bool = False,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> Callable:
    """Fábrica de dependencia FastAPI para autenticar peticiones Bearer mediante KronIAM."""

    def _get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    ) -> AuthUser:
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales Bearer requeridas",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return introspect_kroniam_token(
            credentials.credentials,
            server_url=server_url_provider(),
            client_id=client_id_provider(),
            client_secret=client_secret_provider(),
            resource=resource_provider() if resource_provider else None,
            issuer=issuer_provider() if issuer_provider else None,
            allowed_organizations=allowed_organizations_provider() if allowed_organizations_provider else None,
            admin_subs=admin_subs_provider() if admin_subs_provider else None,
            allow_service_subjects=allow_service_subjects,
            timeout=timeout,
        )

    return _get_current_user


def create_auth_dependency(
    *,
    server_url_provider: Callable[[], str],
    client_id_provider: Callable[[], str],
    client_secret_provider: Callable[[], str],
    resource_provider: Callable[[], str | None] | None = None,
    issuer_provider: Callable[[], str | None] | None = None,
    allowed_organizations_provider: Callable[[], Iterable[str] | str | None] | None = None,
    admin_subs_provider: Callable[[], Iterable[str] | str | None] | None = None,
    allow_service_subjects: bool = False,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> Callable:
    """Dependencia unificada de autenticación por introspección KronIAM (RFC 7662).

    Falla cerrado con ``503`` si faltan ``KRONIAM_SERVER_URL``, ``KRONIAM_API_CLIENT_ID`` o
    ``KRONIAM_API_CLIENT_SECRET`` en cualquier entorno.
    """
    return create_kroniam_dependency(
        server_url_provider=server_url_provider,
        client_id_provider=client_id_provider,
        client_secret_provider=client_secret_provider,
        resource_provider=resource_provider,
        issuer_provider=issuer_provider,
        allowed_organizations_provider=allowed_organizations_provider,
        admin_subs_provider=admin_subs_provider,
        allow_service_subjects=allow_service_subjects,
        timeout=timeout,
    )
