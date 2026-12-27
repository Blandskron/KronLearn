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

import hashlib
import logging
import threading
import time
from collections.abc import Callable, Iterable
from typing import Any

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from kronlearn_shared.security import jwt as jwt_security
from kronlearn_shared.security.jwt import AuthUser, _bearer_scheme, decode_rs256_token

logger = logging.getLogger(__name__)

# Tope del contrato de KronIAM (60 s como máximo).
MAX_INTROSPECTION_CACHE_SECONDS = 60.0
DEFAULT_HTTP_TIMEOUT_SECONDS = 10.0

_cache_lock = threading.Lock()
_discovery_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_introspection_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_kroniam_caches() -> None:
    """Limpia las cachés en memoria de descubrimiento e introspección (útil en tests)."""
    with _cache_lock:
        _discovery_cache.clear()
        _introspection_cache.clear()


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


def _get_introspection_endpoint(
    server_url: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> str:
    normalized = server_url.strip().rstrip("/")
    now = time.time()
    with _cache_lock:
        cached = _discovery_cache.get(normalized)
        if cached and cached[0] > now:
            endpoint = cached[1].get("introspection_endpoint")
            if isinstance(endpoint, str) and endpoint.strip():
                return endpoint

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

    endpoint = metadata.get("introspection_endpoint")
    if not isinstance(endpoint, str) or not endpoint.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Metadatos OIDC de KronIAM sin introspection_endpoint",
        )

    # Cacheamos el descubrimiento 5 minutos para no repetir la consulta en cada arranque.
    with _cache_lock:
        _discovery_cache[normalized] = (now + 300.0, metadata)
    return endpoint.strip()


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
    public_key_path_provider: Callable[[], str | None] | None = None,
    public_key_pem_provider: Callable[[], str | None] | None = None,
    is_production_provider: Callable[[], bool] | None = None,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> Callable:
    """Dependencia unificada: KronIAM (RFC 7662) en producción/cuando está configurado;
    RS256 local únicamente en pruebas/desarrollo cuando KronIAM no está configurado."""

    def _get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    ) -> AuthUser:
        if credentials is None or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales Bearer requeridas",
                headers={"WWW-Authenticate": "Bearer"},
            )

        server_url = (server_url_provider() or "").strip()
        client_id = (client_id_provider() or "").strip()
        client_secret = (client_secret_provider() or "").strip()
        is_prod = is_production_provider() if is_production_provider else False

        if server_url and client_id and client_secret:
            return introspect_kroniam_token(
                credentials.credentials,
                server_url=server_url,
                client_id=client_id,
                client_secret=client_secret,
                resource=resource_provider() if resource_provider else None,
                issuer=issuer_provider() if issuer_provider else None,
                allowed_organizations=allowed_organizations_provider() if allowed_organizations_provider else None,
                admin_subs=admin_subs_provider() if admin_subs_provider else None,
                allow_service_subjects=allow_service_subjects,
                timeout=timeout,
            )

        if is_prod:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="KronIAM es obligatorio en producción (faltan KRONIAM_SERVER_URL/CLIENT_ID/CLIENT_SECRET)",
            )

        pem = public_key_pem_provider() if public_key_pem_provider else None
        if not pem and public_key_path_provider is not None:
            pk_path = public_key_path_provider()
            if pk_path:
                pem = jwt_security.load_public_key_cached(pk_path)
        if pem:
            return decode_rs256_token(credentials.credentials, pem)

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Autenticación KronIAM no configurada",
        )

    return _get_current_user
