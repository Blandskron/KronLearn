"""Utilidades de seguridad compartidas (KronIAM RFC 7662, API Keys y cifrado PII)."""

from kronlearn_shared.security.api_key import (
    UNKNOWN_SERVICE,
    APIKeyValidator,
    create_internal_or_admin_dependency,
    parse_internal_api_keys,
    resolve_internal_api_key,
    service_name_of,
)
from kronlearn_shared.security.encryption import FieldEncryptor, pseudonymize_ref
from kronlearn_shared.security.kroniam import (
    AuthUser,
    clear_kroniam_caches,
    create_auth_dependency,
    create_kroniam_dependency,
    introspect_kroniam_token,
)
from kronlearn_shared.security.rate_limit import SlidingWindowRateLimiter
from kronlearn_shared.security.testing import KronIAMMock

__all__ = [
    "UNKNOWN_SERVICE",
    "APIKeyValidator",
    "AuthUser",
    "FieldEncryptor",
    "KronIAMMock",
    "SlidingWindowRateLimiter",
    "clear_kroniam_caches",
    "create_auth_dependency",
    "create_internal_or_admin_dependency",
    "create_kroniam_dependency",
    "introspect_kroniam_token",
    "parse_internal_api_keys",
    "pseudonymize_ref",
    "resolve_internal_api_key",
    "service_name_of",
]
