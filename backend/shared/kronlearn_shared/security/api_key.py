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

from kronlearn_shared.security.jwt import AuthUser, _bearer_scheme, decode_rs256_token, load_public_key_cached
from kronlearn_shared.security.kroniam import introspect_kroniam_token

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


def create_internal_or_admin_dependency(
    *,
    public_key_path_provider: Callable[[], str | None] | None = None,
    valid_keys_provider: Callable[[], Iterable[str | None]],
    allowed_roles: tuple[str, ...] = ("admin", "instructor", "issuer"),
    public_key_pem_provider: Callable[[], str | None] | None = None,
    kroniam_config_provider: Callable[[], dict[str, str | None]] | None = None,
) -> Callable:
    """Permite acceso a llamadas internas con X-API-KEY válida o token KronIAM/RS256 con rol privilegiado."""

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
                if k_cfg and k_cfg.get("server_url") and k_cfg.get("client_id") and k_cfg.get("client_secret"):
                    user = introspect_kroniam_token(
                        credentials.credentials,
                        server_url=str(k_cfg["server_url"]),
                        client_id=str(k_cfg["client_id"]),
                        client_secret=str(k_cfg["client_secret"]),
                        resource=k_cfg.get("resource"),
                        issuer=k_cfg.get("issuer"),
                        allowed_organizations=k_cfg.get("allowed_organizations"),
                        admin_subs=k_cfg.get("admin_subs"),
                    )
                else:
                    pem = public_key_pem_provider() if public_key_pem_provider else None
                    if not pem:
                        pk_path = public_key_path_provider() if public_key_path_provider else None
                        if not pk_path:
                            if is_internal:
                                return AuthUser(user_ref="internal-service", scopes=["internal"])
                            raise RuntimeError("Debe configurar KronIAM (KRONIAM_SERVER_URL/CLIENT_ID/CLIENT_SECRET) o JWT_PUBLIC_KEY_PATH")
                        pem = load_public_key_cached(pk_path)
                    user = decode_rs256_token(credentials.credentials, pem)
            except HTTPException:
                if is_internal:
                    return AuthUser(user_ref="internal-service", scopes=["internal"])
                raise
            if is_internal or user.has_any_role(allowed_roles):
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
