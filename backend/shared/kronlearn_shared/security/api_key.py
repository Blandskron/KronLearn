"""Validación estricta de API Keys inter-servicio en tiempo constante.

Formato de ``INTERNAL_API_KEYS``: lista separada por comas. Cada entrada es una cadena opaca que el
emisor envía completa en ``X-API-KEY``. Opcionalmente puede llevar el nombre del servicio emisor como
prefijo (``levels:<secreto>``); en ese caso el receptor puede identificar quién llamó. Las entradas sin
prefijo siguen siendo válidas y se identifican como ``unknown``.
"""

import hmac
import logging
from collections.abc import Callable, Iterable

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from kronlearn_shared.security.kroniam import (
    AuthUser,
    ServiceTokenProvider,
    _bearer_scheme,
    extract_service_identity,
    introspect_kroniam_token,
    is_kroniam_introspection_configured,
    kroniam_config_from_env,
)

logger = logging.getLogger(__name__)

UNKNOWN_SERVICE = "unknown"
_SERVICE_NAME_MAX_LEN = 64


def parse_internal_api_keys(raw: str | Iterable[str | None] | None) -> list[str]:
    """Normaliza INTERNAL_API_KEYS (cadena separada por comas o iterable) a una lista de entradas no vacías."""
    if raw is None:
        return []
    items = raw.split(",") if isinstance(raw, str) else raw
    return [k.strip() for k in items if isinstance(k, str) and k.strip()]


def service_name_of(key_entry: str) -> str:
    """Devuelve el servicio declarado en una entrada ``servicio:secreto`` o ``unknown`` si no tiene prefijo."""
    name, sep, secret = key_entry.partition(":")
    name = name.strip().lower()
    if not sep or not secret or not name or len(name) > _SERVICE_NAME_MAX_LEN:
        return UNKNOWN_SERVICE
    if not all(ch.isalnum() or ch in "-_" for ch in name):
        return UNKNOWN_SERVICE
    return name


def resolve_internal_api_key(
    internal_api_keys: str | Iterable[str | None] | None,
    service_name: str,
    legacy_token: str | None = None,
) -> str:
    """Elige la clave que un servicio emisor debe enviar en X-API-KEY.

    Prioridad: la entrada ``<service_name>:...``; si no existe, la primera entrada; como último recurso,
    ``legacy_token`` (tokens IA_*_TOKEN obsoletos, aceptados solo por receptores que los configuren).
    Devuelve cadena vacía si no hay ninguna.
    """
    entries = parse_internal_api_keys(internal_api_keys)
    wanted = service_name.strip().lower()
    for entry in entries:
        if service_name_of(entry) == wanted:
            return entry
    if entries:
        return entries[0]
    token = (legacy_token or "").strip()
    if token:
        logger.warning(
            "Usando token heredado para %s: configure INTERNAL_API_KEYS (los receptores modernos no aceptan IA_*_TOKEN)",
            wanted,
        )
    return token


class APIKeyValidator:
    """Valida el header X-API-KEY usando comparación en tiempo constante."""

    def __init__(self, valid_keys: Iterable[str | None] | str | None) -> None:
        self._keys = parse_internal_api_keys(valid_keys)

    def verify(self, provided_key: str | None) -> str:
        """Verifica que la clave proporcionada coincida con alguna clave configurada."""
        return self._match(provided_key)

    def verify_service(self, provided_key: str | None) -> str:
        """Verifica la clave y devuelve el nombre del servicio emisor (``unknown`` si la entrada no tiene prefijo)."""
        return service_name_of(self._match(provided_key))

    def _match(self, provided_key: str | None) -> str:
        if not self._keys:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Autenticación inter-servicio no configurada",
            )
        if not provided_key or not provided_key.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="X-API-KEY requerida",
            )
        candidate = provided_key.strip()
        for valid in self._keys:
            if hmac.compare_digest(candidate, valid):
                return candidate
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="X-API-KEY inválida",
        )

    def as_dependency(self):
        """Retorna una dependencia FastAPI reutilizable."""

        def _dep(x_api_key: str | None = Header(default=None, alias="X-API-KEY")) -> str:
            return self.verify(x_api_key)

        return _dep


def resolve_internal_auth(
    internal_api_keys: str | Iterable[str | None] | None,
    service_name: str,
    *,
    legacy_token: str | None = None,
    service_token_provider: ServiceTokenProvider | None = None,
) -> tuple[str | None, str | None]:
    """Resuelve credenciales salientes inter-servicio: ``(bearer_token, api_key)``.

    Prioridad progresiva:
    1. Si el servicio tiene cuenta de servicio KronIAM (``KRONIAM_SERVICE_CLIENT_ID``/``SECRET``),
       obtiene un token opaco ``client_credentials`` y devuelve ``(token, None)``.
    2. En caso contrario (o ante fallo transitorio mientras coexiste ``INTERNAL_API_KEYS``),
       usa la clave estática ``servicio:secreto`` y devuelve ``(None, api_key)``.
    """
    provider = service_token_provider or ServiceTokenProvider.from_env()
    if provider.is_configured():
        token = provider.get_token()
        if token:
            return token, None
    api_key = resolve_internal_api_key(internal_api_keys, service_name, legacy_token=legacy_token)
    return None, (api_key or None)


async def aresolve_internal_auth(
    internal_api_keys: str | Iterable[str | None] | None,
    service_name: str,
    *,
    legacy_token: str | None = None,
    service_token_provider: ServiceTokenProvider | None = None,
) -> tuple[str | None, str | None]:
    """Versión asíncrona de ``resolve_internal_auth`` para servicios FastAPI."""
    provider = service_token_provider or ServiceTokenProvider.from_env()
    if provider.is_configured():
        token = await provider.aget_token()
        if token:
            return token, None
    api_key = resolve_internal_api_key(internal_api_keys, service_name, legacy_token=legacy_token)
    return None, (api_key or None)


def verify_internal_caller(
    *,
    x_api_key: str | None = None,
    credentials: HTTPAuthorizationCredentials | None = None,
    valid_keys: Iterable[str | None] | str | None = None,
    kroniam_config: dict[str, str | None] | None = None,
    allowed_services: Iterable[str] | None = None,
    forbidden_detail_factory: Callable[[str], object] | None = None,
) -> str:
    """Valida una llamada inter-servicio aceptando cuenta de servicio/agente KronIAM o ``X-API-KEY``.

    - Con ``Authorization: Bearer``: introspecta en KronIAM con ``allow_service_subjects=True``,
      rechaza cuentas humanas (``401``) y exige exactamente un rol ``service.<nombre>`` (``403``).
    - Con ``X-API-KEY``: valida en tiempo constante contra ``INTERNAL_API_KEYS``.
    - Si se indica ``allowed_services``, comprueba que el emisor pertenezca a la lista (``403``).
    - Si no hay ni KronIAM ni ``INTERNAL_API_KEYS`` configurados, falla cerrado con ``503``.
    """
    keys_list = parse_internal_api_keys(valid_keys)
    has_kroniam = is_kroniam_introspection_configured(kroniam_config)

    caller: str | None = None
    if credentials and credentials.credentials:
        if not has_kroniam or kroniam_config is None:
            if x_api_key and keys_list:
                caller = APIKeyValidator(keys_list).verify_service(x_api_key)
            else:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="KronIAM no está configurado en el servicio",
                )
        else:
            try:
                user = introspect_kroniam_token(
                    credentials.credentials,
                    server_url=str(kroniam_config["server_url"]),
                    client_id=str(kroniam_config["client_id"]),
                    client_secret=str(kroniam_config["client_secret"]),
                    resource=kroniam_config.get("resource"),
                    issuer=kroniam_config.get("issuer"),
                    allowed_organizations=kroniam_config.get("allowed_organizations"),
                    admin_subs=kroniam_config.get("admin_subs"),
                    allow_service_subjects=True,
                )
            except HTTPException:
                if x_api_key and keys_list:
                    caller = APIKeyValidator(keys_list).verify_service(x_api_key)
                else:
                    raise
            else:
                if not user.is_machine_subject:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Solo se aceptan cuentas de servicio o agente en rutas internas",
                        headers={"WWW-Authenticate": 'Bearer error="invalid_token"'},
                    )
                extracted = extract_service_identity(user)
                if not extracted:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="La cuenta de servicio no tiene una identidad service.* válida",
                    )
                caller = extracted
    elif x_api_key and x_api_key.strip():
        caller = APIKeyValidator(keys_list).verify_service(x_api_key)
    else:
        if not keys_list and not has_kroniam:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Autenticación inter-servicio no configurada",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales de servicio (Bearer o X-API-KEY) requeridas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if allowed_services is not None:
        allowed_set = {s.strip().lower() for s in allowed_services if isinstance(s, str) and s.strip()}
        if caller not in allowed_set:
            detail = (
                forbidden_detail_factory(caller)
                if forbidden_detail_factory is not None
                else f"El servicio {caller} no está autorizado para esta operación"
            )
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
    return caller


def create_internal_service_dependency(
    *,
    valid_keys_provider: Callable[[], Iterable[str | None] | str | None],
    kroniam_config_provider: Callable[[], dict[str, str | None] | None] | None = None,
    allowed_services_provider: Callable[[], Iterable[str]] | None = None,
    forbidden_detail_factory: Callable[[str], object] | None = None,
) -> Callable:
    """Dependencia FastAPI unificada para endpoints internos (KronIAM service/agent o X-API-KEY)."""
    cfg_provider = kroniam_config_provider or kroniam_config_from_env

    def _dep(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    ) -> str:
        return verify_internal_caller(
            x_api_key=x_api_key,
            credentials=credentials,
            valid_keys=valid_keys_provider(),
            kroniam_config=cfg_provider(),
            allowed_services=allowed_services_provider() if allowed_services_provider else None,
            forbidden_detail_factory=forbidden_detail_factory,
        )

    return _dep


def create_internal_or_admin_dependency(
    *,
    valid_keys_provider: Callable[[], Iterable[str | None]],
    allowed_roles: tuple[str, ...] = ("admin", "instructor", "issuer"),
    kroniam_config_provider: Callable[[], dict[str, str | None]] | None = None,
) -> Callable:
    """Permite acceso a llamadas internas (X-API-KEY o cuenta service/agent KronIAM) o rol humano privilegiado."""

    def _dep(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    ) -> AuthUser:
        valid_keys = [k.strip() for k in valid_keys_provider() if isinstance(k, str) and k.strip()]
        is_internal = bool(
            x_api_key and valid_keys and any(hmac.compare_digest(x_api_key.strip(), k) for k in valid_keys)
        )

        if credentials and credentials.credentials:
            try:
                k_cfg = kroniam_config_provider() if kroniam_config_provider else None
                if not is_kroniam_introspection_configured(k_cfg) or k_cfg is None:
                    if is_internal:
                        return AuthUser(user_ref="internal-service", scopes=["internal"])
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="KronIAM no está configurado en el servicio",
                    )
                user = introspect_kroniam_token(
                    credentials.credentials,
                    server_url=str(k_cfg["server_url"]),
                    client_id=str(k_cfg["client_id"]),
                    client_secret=str(k_cfg["client_secret"]),
                    resource=k_cfg.get("resource"),
                    issuer=k_cfg.get("issuer"),
                    allowed_organizations=k_cfg.get("allowed_organizations"),
                    admin_subs=k_cfg.get("admin_subs"),
                    allow_service_subjects=True,
                )
            except HTTPException:
                if is_internal:
                    return AuthUser(user_ref="internal-service", scopes=["internal"])
                raise
            if is_internal:
                return user
            if user.is_machine_subject:
                if extract_service_identity(user) or user.has_any_role(allowed_roles):
                    return user
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="La cuenta de servicio no tiene permisos suficientes",
                )
            if user.has_any_role(allowed_roles):
                return user
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Se requieren privilegios de administrador o servicio interno",
            )

        if is_internal:
            return AuthUser(user_ref="internal-service", scopes=["internal"])

        if x_api_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="X-API-KEY inválida",
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales Bearer o X-API-KEY requeridas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _dep
