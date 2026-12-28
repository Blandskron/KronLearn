"""Utilidades criptográficas, integridad SHA-256, HMAC y firma asimétrica Ed25519 para W3C VC."""

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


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


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _load_ed25519_private_key() -> Ed25519PrivateKey | None:
    pem_inline = os.getenv("CERT_SIGNING_PRIVATE_KEY", "").strip()
    pem_bytes: bytes | None = None
    if pem_inline:
        pem_bytes = pem_inline.encode("utf-8")
    else:
        pem_path = os.getenv("CERT_SIGNING_PRIVATE_KEY_PATH", "").strip()
        if pem_path and Path(pem_path).is_file():
            pem_bytes = Path(pem_path).read_bytes()
    if not pem_bytes:
        return None
    key = serialization.load_pem_private_key(pem_bytes, password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise RuntimeError("CERT_SIGNING_PRIVATE_KEY debe ser una clave privada Ed25519 válida")
    return key


def sign_vc_proof(digest_hex: str | None, issuer_base_url: str) -> dict[str, Any] | None:
    """Genera un bloque `proof` W3C Data Integrity Ed25519 si existe clave privada configurada."""
    if not digest_hex:
        return None
    priv = _load_ed25519_private_key()
    if priv is None:
        return None
    sig = priv.sign(digest_hex.encode("utf-8"))
    pub_raw = priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    kid = compute_sha256_bytes(pub_raw)[:16]
    return {
        "type": "DataIntegrityProof",
        "cryptosuite": "eddsa-rdfc-2022",
        "created": datetime.now(timezone.utc).isoformat(),
        "proofPurpose": "assertionMethod",
        "verificationMethod": f"{issuer_base_url.rstrip('/')}/.well-known/jwks.json#{kid}",
        "proofValue": _b64url(sig),
    }


def get_issuer_jwks() -> dict[str, Any]:
    """Expone la clave pública Ed25519 del emisor en formato JWKS (RFC 8037)."""
    priv = _load_ed25519_private_key()
    if priv is None:
        return {"keys": []}
    pub_raw = priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    kid = compute_sha256_bytes(pub_raw)[:16]
    return {
        "keys": [
            {
                "kty": "OKP",
                "crv": "Ed25519",
                "use": "sig",
                "alg": "EdDSA",
                "kid": kid,
                "x": _b64url(pub_raw),
            }
        ]
    }
