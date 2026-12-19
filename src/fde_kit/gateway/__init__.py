"""Model gateway bricks: Savant, any OpenAI-compatible endpoint, and offline."""

from fde_kit.gateway.offline import OfflineExhausted, ScriptedClient
from fde_kit.gateway.openai_compat import EmptyCompletion, OpenAICompatibleClient
from fde_kit.gateway.pricing import (
    DEFAULT_PRICING,
    SAVANT_PRICING,
    Pricing,
    priced_usage,
    pricing_for,
)
from fde_kit.gateway.savant import savant_client

__all__ = [
    "DEFAULT_PRICING",
    "SAVANT_PRICING",
    "EmptyCompletion",
    "OfflineExhausted",
    "OpenAICompatibleClient",
    "Pricing",
    "ScriptedClient",
    "priced_usage",
    "pricing_for",
    "savant_client",
]
