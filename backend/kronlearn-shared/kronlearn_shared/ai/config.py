"""Configuración dinámica de proveedores y enrutamiento de IA agnóstico."""

import os
from dataclasses import dataclass, field
from typing import Literal

from kronlearn_shared.ai.privacy import PrivacyMode

ProviderKind = Literal["ollama", "groq", "openai_compatible", "gemini", "deterministic"]

DEFAULT_BASE_URLS: dict[str, str] = {
    "ollama": "http://localhost:11434/v1",
    "groq": "https://api.groq.com/openai/v1",
    "openai_compatible": "https://api.openai.com/v1",
}

DEFAULT_MODELS: dict[str, str] = {
    "ollama": "qwen2.5:7b",
    "groq": "openai/gpt-oss-20b",
    "openai_compatible": "gpt-4o-mini",
    "gemini": "gemini-2.0-flash",
    "deterministic": "deterministic-fallback",
}


@dataclass(frozen=True)
class ProviderConfig:
    """Configuración de un proveedor LLM individual."""

    kind: ProviderKind
    model: str
    base_url: str | None = None
    api_key: str = ""
    timeout_seconds: float = 30.0
    temperature: float = 0.4
    max_tokens: int = 1200


@dataclass
class AIRoutingConfig:
    """Cadena de proveedores configurada dinámicamente desde variables de entorno."""

    providers: list[ProviderConfig] = field(default_factory=list)
    max_retries: int = 2
    retry_base_delay: float = 0.5
    privacy_mode: PrivacyMode = "redacted-external"

    @classmethod
    def from_env(
        cls,
        primary_provider: str | None = None,
        primary_model: str | None = None,
        primary_base_url: str | None = None,
        primary_api_key: str | None = None,
        fallback_chain: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 1200,
        privacy_mode: PrivacyMode | None = None,
    ) -> "AIRoutingConfig":
        explicit_primary = (primary_provider or os.getenv("LLM_PROVIDER") or "").strip().lower()
        raw_primary = explicit_primary
        if not raw_primary:
            if os.getenv("GROQ_API_KEY"):
                raw_primary = "groq"
            elif os.getenv("OLLAMA_BASE_URL"):
                raw_primary = "ollama"
            elif os.getenv("OPENAI_API_KEY"):
                raw_primary = "openai_compatible"
            else:
                raw_primary = "deterministic"

        chain_str = fallback_chain or os.getenv("LLM_FALLBACK_CHAIN") or f"{raw_primary},deterministic"
        chain = [p.strip().lower() for p in chain_str.split(",") if p.strip()]
        if explicit_primary:
            chain = [explicit_primary] + [p for p in chain if p != explicit_primary]
        if "deterministic" not in chain:
            chain.append("deterministic")

        # `privacy_mode` explícito (por ejemplo, el usuario no consintió el envío a proveedores externos)
        # prevalece sobre la variable de entorno, pero nunca relaja un `strict-local` global.
        raw_mode = (os.getenv("LLM_PRIVACY_MODE") or "redacted-external").strip().lower()
        env_mode: PrivacyMode = "strict-local" if raw_mode == "strict-local" else "redacted-external"
        privacy_mode = "strict-local" if "strict-local" in (env_mode, privacy_mode) else "redacted-external"

        configs: list[ProviderConfig] = []
        for idx, kind in enumerate(chain):
            if kind not in ("ollama", "groq", "openai_compatible", "gemini", "deterministic"):
                continue
            if privacy_mode == "strict-local" and kind in ("groq", "openai_compatible", "gemini"):
                continue
            if idx == 0:
                model = primary_model or os.getenv("LLM_MODEL") or DEFAULT_MODELS[kind]
                base_url = primary_base_url or os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URLS.get(kind)
                api_key = primary_api_key or os.getenv("LLM_API_KEY") or cls._key_for_kind(kind)
            else:
                model = os.getenv(f"{kind.upper()}_MODEL") or DEFAULT_MODELS[kind]
                base_url = os.getenv(f"{kind.upper()}_BASE_URL") or DEFAULT_BASE_URLS.get(kind)
                api_key = cls._key_for_kind(kind)

            # Omitir proveedores remotos sin API key configurada (excepto ollama y deterministic)
            if kind in ("groq", "openai_compatible", "gemini") and not api_key:
                continue

            configs.append(
                ProviderConfig(
                    kind=kind,  # type: ignore[arg-type]
                    model=model,
                    base_url=base_url,
                    api_key=api_key,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            )

        if not configs:
            configs.append(ProviderConfig(kind="deterministic", model="deterministic-fallback"))
        return cls(providers=configs, privacy_mode=privacy_mode)

    @staticmethod
    def _key_for_kind(kind: str) -> str:
        if kind == "groq":
            return os.getenv("GROQ_API_KEY", "")
        if kind == "gemini":
            return os.getenv("GEMINI_API_KEY", "")
        if kind == "openai_compatible":
            return os.getenv("OPENAI_API_KEY", "")
        return ""
