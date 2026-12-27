"""Controles de privacidad y redacción PII antes de inferencia en LLM externos."""

import re
from typing import Literal

PrivacyMode = Literal["redacted-external", "strict-local"]

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_RUT_RE = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?)?\d{3,4}[\s-]?\d{4}(?!\w)")
_BEARER_RE = re.compile(r"\b(?:Bearer\s+[A-Za-z0-9\-._~+/]+=*|sk-[A-Za-z0-9]{16,}|gsk_[A-Za-z0-9]{16,})\b")


class PIIRedactor:
    """Enmascara datos personales identificables antes de enviar prompts a proveedores externos."""

    @staticmethod
    def redact_text(text: str) -> str:
        redacted = _BEARER_RE.sub("[REDACTED_SECRET]", text)
        redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
        redacted = _RUT_RE.sub("[REDACTED_ID]", redacted)
        redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
        return redacted

    @classmethod
    def redact_messages(cls, messages: list[dict[str, str]]) -> list[dict[str, str]]:
        return [
            {
                "role": m.get("role", "user"),
                "content": cls.redact_text(m.get("content", "")),
            }
            for m in messages
        ]
