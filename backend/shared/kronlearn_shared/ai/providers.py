"""Adaptadores de proveedores LLM (Ollama, Groq, OpenAI-compatible, Gemini, Deterministic)."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from kronlearn_shared.ai.config import ProviderConfig


class ProviderError(RuntimeError):
    """Error recuperable de proveedor LLM."""


class RateLimitError(ProviderError):
    """Error HTTP 429 de límite de tasa."""


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    total_tokens: int = 0


class LLMProvider(Protocol):
    config: ProviderConfig

    async def generate(
        self,
        messages: list[dict[str, str]],
        json_mode: bool = False,
    ) -> LLMResponse: ...


class OpenAICompatibleProvider:
    """Adaptador unificado vía httpx para Ollama, Groq, vLLM, OpenRouter y OpenAI."""

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    async def generate(self, messages: list[dict[str, str]], json_mode: bool = False) -> LLMResponse:
        base = (self.config.base_url or "").rstrip("/")
        url = f"{base}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"

        payload: dict = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Error de red/conexión en {self.config.kind}: {exc}") from exc

        if resp.status_code == 429:
            raise RateLimitError(f"Rate limit 429 en proveedor {self.config.kind}")
        if resp.status_code >= 400:
            raise ProviderError(f"Error {resp.status_code} en {self.config.kind}: {resp.text[:200]}")

        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            tokens = int(data.get("usage", {}).get("total_tokens", 0) or 0)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Respuesta JSON inválida de {self.config.kind}: {exc}") from exc
        return LLMResponse(content=content, provider=self.config.kind, model=self.config.model, total_tokens=tokens)


class GeminiProvider:
    """Adaptador REST para Google AI Studio (Gemini)."""

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    async def generate(self, messages: list[dict[str, str]], json_mode: bool = False) -> LLMResponse:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model}:generateContent"
        headers = {"x-goog-api-key": self.config.api_key or ""}
        combined = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
        payload: dict = {
            "contents": [{"parts": [{"text": combined}]}],
            "generationConfig": {"temperature": self.config.temperature, "maxOutputTokens": self.config.max_tokens},
        }
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Error de red/conexión en Gemini: {exc}") from exc

        if resp.status_code == 429:
            raise RateLimitError("Rate limit 429 en Gemini")
        if resp.status_code >= 400:
            raise ProviderError(f"Error {resp.status_code} en Gemini: {resp.text[:200]}")

        try:
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Respuesta JSON inválida de Gemini: {exc}") from exc
        return LLMResponse(content=content, provider="gemini", model=self.config.model)


class DeterministicFallbackProvider:
    """Respaldo offline garantizado cuando no hay proveedores externos disponibles."""

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    async def generate(self, messages: list[dict[str, str]], json_mode: bool = False) -> LLMResponse:
        raise ProviderError("deterministic_fallback_invoked")


def build_provider(config: ProviderConfig) -> LLMProvider:
    if config.kind == "gemini":
        return GeminiProvider(config)
    if config.kind == "deterministic":
        return DeterministicFallbackProvider(config)
    return OpenAICompatibleProvider(config)
