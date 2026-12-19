"""Model gateway bricks: Savant, any OpenAI-compatible endpoint, and offline."""

from fde_kit.gateway.offline import OfflineExhausted, ScriptedClient
from fde_kit.gateway.openai_compat import EmptyCompletion, OpenAICompatibleClient
from fde_kit.gateway.pricing import Pricing, priced_usage
from fde_kit.gateway.savant import savant_client

__all__ = [
    "EmptyCompletion",
    "OfflineExhausted",
    "OpenAICompatibleClient",
    "Pricing",
    "ScriptedClient",
    "priced_usage",
    "savant_client",
]
