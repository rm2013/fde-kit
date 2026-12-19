"""SubQ Savant client factory.

Savant speaks the OpenAI-compatible chat-completions protocol, so it is the
same brick with different environment defaults. Swapping the endpoint is a
manifest change, not a code change.
"""

from __future__ import annotations

import os

from fde_kit.gateway.openai_compat import OpenAICompatibleClient
from fde_kit.gateway.pricing import SAVANT_PRICING, Pricing

SUBQ_BASE_URL = "https://api.subq.ai/v1"
SUBQ_MODEL = "subq-savant-1.4"


def savant_client(
    *,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    pricing: Pricing | None = None,
    timeout: float = 900.0,
) -> OpenAICompatibleClient:
    resolved_key = api_key or os.getenv("SUBQ_API_KEY")
    if not resolved_key:
        raise ValueError(
            "SUBQ_API_KEY is not set. Use the offline model for demos and tests, "
            "or export a key from console.subq.ai."
        )
    return OpenAICompatibleClient(
        model=model or os.getenv("SUBQ_MODEL", SUBQ_MODEL),
        base_url=base_url or os.getenv("SUBQ_BASE_URL", SUBQ_BASE_URL),
        api_key=resolved_key,
        pricing=pricing or SAVANT_PRICING,
        timeout=timeout,
    )
