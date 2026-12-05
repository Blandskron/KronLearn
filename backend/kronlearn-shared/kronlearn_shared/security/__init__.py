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

__all__ = [
    "UNKNOWN_SERVICE",
    "APIKeyValidator",
    "AuthUser",
    "FieldEncryptor",
    "SlidingWindowRateLimiter",
    "create_internal_or_admin_dependency",
    "create_jwt_dependency",
    "decode_rs256_token",
    "load_public_key_cached",
    "parse_internal_api_keys",
    "pseudonymize_ref",
    "resolve_internal_api_key",
    "service_name_of",
]
