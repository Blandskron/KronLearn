"""Gateway de IA con reintentos, fallback multi-proveedor y validación Pydantic v2."""

from collections import deque
import asyncio
import json
import logging
import time
from typing import Callable, TypeVar

from pydantic import BaseModel, ValidationError

from kronlearn_shared.ai.config import AIRoutingConfig
from kronlearn_shared.ai.privacy import PIIRedactor, PrivacyMode
from kronlearn_shared.ai.providers import LLMResponse, ProviderError, build_provider
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.orchestration import AITraceEntry
from kronlearn_shared.security.encryption import pseudonymize_ref

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMGateway:
    """Orquesta llamadas a proveedores LLM locales/remotos con resiliencia y validación."""

    def __init__(self, routing: AIRoutingConfig | None = None, max_traces: int = 1000) -> None:
        self.routing = routing or AIRoutingConfig.from_env()
        self.traces: deque[AITraceEntry] = deque(maxlen=max_traces)

    async def generate_text(
        self,
        messages: list[dict[str, str]],
        fallback_fn: Callable[[], str],
        capability: str = "general",
        user_ref: str = "system",
    ) -> LLMResponse:
        trace_id = get_trace_id() or "no-trace"
        safe_user_ref = pseudonymize_ref(user_ref)
        for cfg in self.routing.providers:
            if cfg.kind == "deterministic":
                break
            provider = build_provider(cfg)
            outbound = (
                PIIRedactor.redact_messages(messages)
                if cfg.kind in ("groq", "openai_compatible", "gemini")
                else messages
            )
            for attempt in range(self.routing.max_retries + 1):
                t0 = time.perf_counter()
                try:
                    resp = await provider.generate(outbound, json_mode=False)
                    self.traces.append(
                        AITraceEntry(
                            trace_id=trace_id,
                            agent_name=capability,
                            user_ref=safe_user_ref,
                            model_name=f"{cfg.kind}:{cfg.model}",
                            latency_ms=int((time.perf_counter() - t0) * 1000),
                            schema_valid=True,
                        )
                    )
                    return resp
                except ProviderError as exc:
                    logger.warning("Proveedor %s fallo (intento %s): %s", cfg.kind, attempt + 1, exc)
                    if attempt < self.routing.max_retries:
                        await asyncio.sleep(self.routing.retry_base_delay * (2**attempt))

        self.traces.append(
            AITraceEntry(
                trace_id=trace_id,
                agent_name=capability,
                user_ref=safe_user_ref,
                model_name="deterministic-fallback",
                fallback_used=True,
                schema_valid=True,
            )
        )
        return LLMResponse(content=fallback_fn(), provider="deterministic", model="deterministic-fallback")

    async def generate_structured(
        self,
        schema: type[T],
        messages: list[dict[str, str]],
        fallback_fn: Callable[[], T],
        capability: str = "structured",
        user_ref: str = "system",
    ) -> T:
        trace_id = get_trace_id() or "no-trace"
        safe_user_ref = pseudonymize_ref(user_ref)
        for cfg in self.routing.providers:
            if cfg.kind == "deterministic":
                break
            provider = build_provider(cfg)
            base_messages = (
                PIIRedactor.redact_messages(messages)
                if cfg.kind in ("groq", "openai_compatible", "gemini")
                else list(messages)
            )
            current_messages = list(base_messages)
            for attempt in range(self.routing.max_retries + 1):
                t0 = time.perf_counter()
                try:
                    resp = await provider.generate(current_messages, json_mode=True)
                    raw = json.loads(resp.content)
                    parsed = schema.model_validate(raw)
                    self.traces.append(
                        AITraceEntry(
                            trace_id=trace_id,
                            agent_name=capability,
                            user_ref=safe_user_ref,
                            model_name=f"{cfg.kind}:{cfg.model}",
                            latency_ms=int((time.perf_counter() - t0) * 1000),
                            schema_valid=True,
                        )
                    )
                    return parsed
                except (json.JSONDecodeError, ValidationError) as exc:
                    logger.warning("JSON/Schema inválido en %s (%s): %s", cfg.kind, attempt + 1, exc)
                    current_messages = current_messages + [
                        {
                            "role": "user",
                            "content": f"El JSON anterior no cumple el esquema ({exc}). Corrige y devuelve únicamente JSON válido.",
                        }
                    ]
                except ProviderError as exc:
                    logger.warning("Error proveedor %s (intento %s): %s", cfg.kind, attempt + 1, exc)
                    if attempt < self.routing.max_retries:
                        await asyncio.sleep(self.routing.retry_base_delay * (2**attempt))

        self.traces.append(
            AITraceEntry(
                trace_id=trace_id,
                agent_name=capability,
                user_ref=safe_user_ref,
                model_name="deterministic-fallback",
                fallback_used=True,
                schema_valid=True,
            )
        )
        return fallback_fn()


_GATEWAY_CACHE: dict[tuple[object, ...], LLMGateway] = {}


def get_llm_gateway(
    *,
    primary_provider: str | None = None,
    primary_model: str | None = None,
    primary_base_url: str | None = None,
    primary_api_key: str | None = None,
    fallback_chain: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 1200,
    privacy_mode: PrivacyMode | None = None,
) -> LLMGateway:
    """Retorna una instancia reutilizable de LLMGateway por configuración para preservar trazas.

    ``privacy_mode="strict-local"`` excluye los proveedores externos (usuario sin consentimiento de IA externa).
    """
    routing = AIRoutingConfig.from_env(
        primary_provider=primary_provider,
        primary_model=primary_model,
        primary_base_url=primary_base_url,
        primary_api_key=primary_api_key,
        fallback_chain=fallback_chain,
        temperature=temperature,
        max_tokens=max_tokens,
        privacy_mode=privacy_mode,
    )
    cache_key: tuple[object, ...] = (
        routing.privacy_mode,
        tuple(routing.providers),
        routing.max_retries,
        routing.retry_base_delay,
    )
    gw = _GATEWAY_CACHE.get(cache_key)
    if gw is None:
        gw = LLMGateway(routing=routing)
        _GATEWAY_CACHE[cache_key] = gw
    return gw


def clear_llm_gateway_cache() -> None:
    """Limpia la caché de instancias LLMGateway (útil en pruebas)."""
    _GATEWAY_CACHE.clear()
