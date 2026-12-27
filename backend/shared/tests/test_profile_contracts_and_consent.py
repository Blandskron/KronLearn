"""Contratos de perfil, verificador de consentimientos (caché y fallo cerrado) y modo de privacidad LLM."""

import asyncio

import pytest

from kronlearn_shared.ai import AIRoutingConfig
from kronlearn_shared.contracts import (
    CONSENT_PURPOSES,
    REQUIRED_CONSENT_PURPOSES,
    LearnerProfile,
    ProfileSummaryContract,
    profile_url,
)
from kronlearn_shared.http import InternalServiceClient, ServiceResult
from kronlearn_shared.privacy import ConsentChecker


def test_profile_contracts_and_registry():
    assert "educational_profiling" in REQUIRED_CONSENT_PURPOSES <= set(CONSENT_PURPOSES)
    assert profile_url("http://profile:8001/", "consent_status", user_ref="anon%3A1") == (
        "http://profile:8001/api/v1/privacy/internal/consents/anon%3A1"
    )
    summary = ProfileSummaryContract(user_ref="u1", target_topic="Python")
    assert "age" not in summary.model_dump()
    legacy = LearnerProfile(user_ref="u1", target_topic="Python", learning_goals=["x"])
    assert legacy.status == "diagnosed"  # compatibilidad con perfiles construidos por otros servicios


class _Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def fake_profile(monkeypatch):
    calls = []
    state = {"granted": ["educational_profiling"], "ok": True}

    async def _get_json(self, url, *, token=None, api_key=None, default):
        calls.append((url, api_key))
        if not state["ok"]:
            return ServiceResult(ok=False, data=default, status_code=503, degraded=True)
        body = {"user_ref": "u1", "policy_version": "2026.12.1", "granted": state["granted"]}
        return ServiceResult(ok=True, data=body, status_code=200)

    monkeypatch.setattr(InternalServiceClient, "get_json", _get_json)
    return calls, state


def test_consent_checker_caches_and_expires(fake_profile):
    calls, state = fake_profile
    clock = _Clock()
    checker = ConsentChecker(profile_base_url=lambda: "http://profile", api_key=lambda: "coaching:s", clock=clock)

    assert asyncio.run(checker.has("u1", "educational_profiling")) is True
    assert asyncio.run(checker.has("u1", "affective_coaching")) is False
    assert len(calls) == 1 and calls[0][1] == "coaching:s"

    state["granted"] = ["educational_profiling", "affective_coaching"]
    clock.now = 30
    assert asyncio.run(checker.has("u1", "affective_coaching")) is False  # aún en caché
    clock.now = 61
    assert asyncio.run(checker.has("u1", "affective_coaching")) is True
    assert len(calls) == 2


def test_consent_checker_fails_closed(fake_profile):
    _, state = fake_profile
    state["ok"] = False
    checker = ConsentChecker(profile_base_url=lambda: "http://profile", api_key=lambda: "k")
    assert asyncio.run(checker.granted("u1")) == frozenset()
    no_key = ConsentChecker(profile_base_url=lambda: "http://profile", api_key=lambda: None)
    assert asyncio.run(no_key.has("u1", "educational_profiling")) is False
    with pytest.raises(ValueError):
        asyncio.run(checker.has("u1", "marketing"))


def test_privacy_mode_override_drops_external_providers(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.delenv("LLM_PRIVACY_MODE", raising=False)
    external = AIRoutingConfig.from_env(primary_provider="groq", fallback_chain="groq,deterministic")
    local = AIRoutingConfig.from_env(
        primary_provider="groq", fallback_chain="groq,deterministic", privacy_mode="strict-local"
    )
    assert external.privacy_mode == "redacted-external"
    assert any(p.kind == "groq" for p in external.providers)
    assert local.privacy_mode == "strict-local"
    assert all(p.kind not in ("groq", "openai_compatible", "gemini") for p in local.providers)
