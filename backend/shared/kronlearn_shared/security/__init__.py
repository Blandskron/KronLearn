"""Utilidades de seguridad compartidas."""

from kronlearn_shared.security.api_key import (
    UNKNOWN_SERVICE,
    APIKeyValidator,
    create_internal_or_admin_dependency,
    parse_internal_api_keys,
    resolve_internal_api_key,
    service_name_of,
)
from kronlearn_shared.security.encryption import FieldEncryptor, pseudonymize_ref
from kronlearn_shared.security.rate_limit import SlidingWindowRateLimiter
from kronlearn_shared.security.jwt import (
    AuthUser,
    create_jwt_dependency,
    decode_rs256_token,
    load_public_key_cached,
)
from kronlearn_shared.security.kroniam import (
    clear_kroniam_caches,
    create_auth_dependency,
    create_kroniam_dependency,
    introspect_kroniam_token,
)

__all__ = [
    "UNKNOWN_SERVICE",
    "APIKeyValidator",
    "AuthUser",
    "FieldEncryptor",
    "SlidingWindowRateLimiter",
    "clear_kroniam_caches",
    "create_auth_dependency",
    "create_internal_or_admin_dependency",
    "create_jwt_dependency",
    "create_kroniam_dependency",
    "decode_rs256_token",
    "introspect_kroniam_token",
    "load_public_key_cached",
    "parse_internal_api_keys",
    "pseudonymize_ref",
    "resolve_internal_api_key",
    "service_name_of",
]
