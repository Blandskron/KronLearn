"""Utilidades de seguridad compartidas (KronIAM RFC 7662, cuentas de servicio, API Keys y cifrado PII)."""

from kronlearn_shared.security.api_key import (
    UNKNOWN_SERVICE,
    APIKeyValidator,
    aresolve_internal_auth,
    create_internal_or_admin_dependency,
    create_internal_service_dependency,
    parse_internal_api_keys,
    resolve_internal_api_key,
    resolve_internal_auth,
    service_name_of,
    verify_internal_caller,
)
from kronlearn_shared.security.encryption import FieldEncryptor, pseudonymize_ref
from kronlearn_shared.security.kroniam import (
    SERVICE_ROLE_PREFIX,
    SERVICE_SUBJECT_TYPES,
    AuthUser,
    ServiceTokenProvider,
    clear_kroniam_caches,
    create_auth_dependency,
    create_kroniam_dependency,
    extract_service_identity,
    introspect_kroniam_token,
    is_kroniam_introspection_configured,
    kroniam_config_from_env,
)
from kronlearn_shared.security.rate_limit import SlidingWindowRateLimiter
from kronlearn_shared.security.testing import KronIAMMock

__all__ = [
    "SERVICE_ROLE_PREFIX",
    "SERVICE_SUBJECT_TYPES",
    "UNKNOWN_SERVICE",
    "APIKeyValidator",
    "AuthUser",
    "FieldEncryptor",
    "KronIAMMock",
    "ServiceTokenProvider",
    "SlidingWindowRateLimiter",
    "aresolve_internal_auth",
    "clear_kroniam_caches",
    "create_auth_dependency",
    "create_internal_or_admin_dependency",
    "create_internal_service_dependency",
    "create_kroniam_dependency",
    "extract_service_identity",
    "introspect_kroniam_token",
    "is_kroniam_introspection_configured",
    "kroniam_config_from_env",
    "parse_internal_api_keys",
    "pseudonymize_ref",
    "resolve_internal_api_key",
    "resolve_internal_auth",
    "service_name_of",
    "verify_internal_caller",
]
