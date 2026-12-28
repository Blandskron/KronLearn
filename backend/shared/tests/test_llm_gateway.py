"""Tests unitarios del LLMGateway agnóstico (Groq 429 -> Ollama -> Fallback determinista)."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel

from kronlearn_shared.ai import AIRoutingConfig, LLMGateway, ProviderConfig


class _SampleOut(BaseModel):
    topic: str
    score: int


@pytest.mark.asyncio
async def test_gateway_fallbacks_from_groq_429_to_ollama_and_repairs_json():
    routing = AIRoutingConfig(
        providers=[
            ProviderConfig(kind="groq", model="openai/gpt-oss-20b", base_url="https://api.groq.com/openai/v1", api_key="g-key"),
            ProviderConfig(kind="ollama", model="qwen2.5:7b", base_url="http://localhost:11434/v1"),
            ProviderConfig(kind="deterministic", model="deterministic-fallback"),
        ],
        max_retries=1,
        retry_base_delay=0.0,
    )
    gw = LLMGateway(routing=routing)

    r_429 = MagicMock(status_code=429, text="rate limit")
    r_bad_json = MagicMock(status_code=200)
    r_bad_json.json.return_value = {"choices": [{"message": {"content": "{bad json"}}]}
    r_valid_ollama = MagicMock(status_code=200)
    r_valid_ollama.json.return_value = {
        "choices": [{"message": {"content": '{"topic": "Matemáticas", "score": 95}'}}],
        "usage": {"total_tokens": 42},
    }

    with patch(
        "httpx.AsyncClient.post",
        new=AsyncMock(side_effect=[r_429, r_429, r_bad_json, r_valid_ollama]),
    ):
        result = await gw.generate_structured(
            schema=_SampleOut,
            messages=[{"role": "user", "content": "Evalúa"}],
            fallback_fn=lambda: _SampleOut(topic="Fallback", score=50),
            capability="evaluation",
        )

    assert result.topic == "Matemáticas"
    assert result.score == 95
    assert gw.traces[-1].model_name == "ollama:qwen2.5:7b"
    assert gw.traces[-1].fallback_used is False


@pytest.mark.asyncio
async def test_gateway_uses_deterministic_fallback_when_all_providers_fail():
    routing = AIRoutingConfig(
        providers=[
            ProviderConfig(kind="ollama", model="llama3.1:8b", base_url="http://localhost:11434/v1"),
            ProviderConfig(kind="deterministic", model="deterministic-fallback"),
        ],
        max_retries=0,
    )
    gw = LLMGateway(routing=routing)

    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=MagicMock(status_code=503, text="down"))):
        resp = await gw.generate_text(
            messages=[{"role": "user", "content": "Hola"}],
            fallback_fn=lambda: "respuesta-respaldo",
            capability="coaching",
        )

    assert resp.provider == "deterministic"
    assert resp.content == "respuesta-respaldo"
    assert gw.traces[-1].fallback_used is True


@pytest.mark.asyncio
async def test_gateway_redacts_pii_before_external_provider():
    routing = AIRoutingConfig(
        providers=[
            ProviderConfig(
                kind="groq",
                model="openai/gpt-oss-20b",
                base_url="https://api.groq.com/openai/v1",
                api_key="g-key",
            ),
            ProviderConfig(kind="deterministic", model="deterministic-fallback"),
        ],
        max_retries=0,
        retry_base_delay=0.0,
    )
    gw = LLMGateway(routing=routing)

    r_ok = MagicMock(status_code=200)
    r_ok.json.return_value = {
        "choices": [{"message": {"content": "Respuesta segura"}}],
        "usage": {"total_tokens": 12},
    }

    mock_post = AsyncMock(return_value=r_ok)
    with patch("httpx.AsyncClient.post", new=mock_post):
        resp = await gw.generate_text(
            messages=[
                {
                    "role": "user",
                    "content": "Soy ada@kronlearn.ai, RUT 12.345.678-9, tel +56 9 8765 4321",
                }
            ],
            fallback_fn=lambda: "fallback",
        )
    assert resp.content == "Respuesta segura"
    sent_payload = mock_post.call_args.kwargs["json"]
    sent_content = sent_payload["messages"][0]["content"]
    assert "ada@kronlearn.ai" not in sent_content
    assert "12.345.678-9" not in sent_content
    assert "8765 4321" not in sent_content
    assert "[REDACTED_EMAIL]" in sent_content
    assert "[REDACTED_ID]" in sent_content
    assert "[REDACTED_PHONE]" in sent_content


def test_routing_strict_local_blocks_external_providers(monkeypatch):
    monkeypatch.setenv("LLM_PRIVACY_MODE", "strict-local")
    monkeypatch.setenv("GROQ_API_KEY", "g-secret")
    monkeypatch.setenv("LLM_FALLBACK_CHAIN", "groq,ollama,deterministic")
    cfg = AIRoutingConfig.from_env(primary_provider="groq")
    kinds = [p.kind for p in cfg.providers]
    assert "groq" not in kinds
    assert "ollama" in kinds
    assert "deterministic" in kinds
