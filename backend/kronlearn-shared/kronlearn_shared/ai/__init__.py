"""Módulo de Gateway IA agnóstico de proveedores para KronLearn."""

from kronlearn_shared.ai.config import AIRoutingConfig, ProviderConfig
from kronlearn_shared.ai.gateway import LLMGateway
from kronlearn_shared.ai.privacy import PIIRedactor, PrivacyMode
from kronlearn_shared.ai.providers import LLMResponse, ProviderError, RateLimitError

__all__ = [
    "AIRoutingConfig",
    "LLMGateway",
    "LLMResponse",
    "PIIRedactor",
    "PrivacyMode",
    "ProviderConfig",
    "ProviderError",
    "RateLimitError",
]
