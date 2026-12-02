"""Utilidades criptográficas y de integridad SHA-256 para credenciales."""

import hashlib
import hmac
import json
import os
from typing import Any


def compute_sha256_bytes(data: bytes) -> str:
    """Calcula el digest SHA-256 hexadecimal de bytes."""
    return hashlib.sha256(data).hexdigest()


def compute_credential_digest(snapshot: dict[str, Any]) -> str:
    """Calcula SHA-256 canónico (JSON ordenado) del snapshot académico inmutable."""
    canonical = json.dumps(snapshot, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return compute_sha256_bytes(canonical.encode("utf-8"))


def sign_digest_hmac(digest_hex: str) -> str | None:
    """Firma HMAC-SHA256 opcional usando secreto externo (`CERT_SIGNING_SECRET`)."""
    secret = os.getenv("CERT_SIGNING_SECRET", "").strip()
    if not secret:
        return None
    return hmac.new(secret.encode("utf-8"), digest_hex.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_digest_hmac(digest_hex: str, signature_hex: str | None) -> bool:
    """Verifica firma HMAC-SHA256 cuando existe clave configurada."""
    if not signature_hex:
        return False
    expected = sign_digest_hmac(digest_hex)
    if not expected:
        return False
    return hmac.compare_digest(expected, signature_hex)
