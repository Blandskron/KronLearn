"""Cifrado selectivo de campos sensibles y seudonimización HMAC-SHA256."""

import base64
import hashlib
import hmac
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

_ENC_PREFIX = "enc:v1:"


def _is_prod() -> bool:
    return os.getenv("APP_ENV", os.getenv("ENV", "dev")).strip().lower() in ("prod", "production")


class FieldEncryptor:
    """Cifrado simétrico autenticado (Fernet AES-128-CBC + HMAC-SHA256) para columnas sensibles."""

    def __init__(self, secret: str | None = None) -> None:
        raw = secret if secret is not None else os.getenv("PII_ENCRYPTION_KEY", "")
        if not raw.strip() and _is_prod():
            raise RuntimeError("PII_ENCRYPTION_KEY es obligatoria en producción")
        self._fernet: Fernet | None = None
        if raw.strip():
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b"kronlearn-pii-fernet-v1",
                info=b"field-encryptor",
            )
            derived = hkdf.derive(raw.strip().encode("utf-8"))
            self._fernet = Fernet(base64.urlsafe_b64encode(derived))

    @property
    def enabled(self) -> bool:
        return self._fernet is not None

    def encrypt_text(self, plaintext: str) -> str:
        if not self._fernet or not plaintext or plaintext.startswith(_ENC_PREFIX):
            return plaintext
        token = self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")
        return f"{_ENC_PREFIX}{token}"

    def decrypt_text(self, value: str) -> str:
        if not self._fernet or not value or not value.startswith(_ENC_PREFIX):
            return value
        token = value[len(_ENC_PREFIX) :].encode("ascii")
        try:
            return self._fernet.decrypt(token).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("No se pudo descifrar el campo protegido") from exc


def pseudonymize_ref(user_ref: str, salt: str | None = None) -> str:
    """Genera un identificador seudonimizado irreversible mediante HMAC-SHA256."""
    if not user_ref or user_ref == "system":
        return user_ref
    raw_salt = salt if salt is not None else os.getenv("PII_PSEUDONYM_SALT", "")
    if not raw_salt.strip():
        if _is_prod():
            raise RuntimeError("PII_PSEUDONYM_SALT es obligatorio en producción")
        raw_salt = "kronlearn-default-salt"
    key = raw_salt.encode("utf-8")
    digest = hmac.new(key, user_ref.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"anon:{digest[:24]}"
