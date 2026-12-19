"""SubQ Savant client factory.

Savant speaks the OpenAI-compatible chat-completions protocol, so it is the
same brick with different environment defaults. The endpoint and model are
deployment configuration read from the environment (`SUBQ_BASE_URL`,
`SUBQ_MODEL`), never constants in this file.
"""

from __future__ import annotations

import os

from fde_kit.gateway.openai_compat import OpenAICompatibleClient
from fde_kit.gateway.pricing import Pricing


def savant_client(
    *,
    pricing: Pricing,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    temperature: float | None = None,
    timeout: float = 900.0,
    max_retries: int = 2,
) -> OpenAICompatibleClient:
    resolved_key = api_key or os.getenv("SUBQ_API_KEY")
    if not resolved_key:
        raise ValueError(
            "SUBQ_API_KEY is not set. Use the offline model for demos and tests, "
            "or export a key from console.subq.ai."
        )
    resolved_model = model or os.getenv("SUBQ_MODEL")
    if not resolved_model:
        raise ValueError("SUBQ_MODEL is not set; see .env.example")
    resolved_base_url = base_url or os.getenv("SUBQ_BASE_URL")
    if not resolved_base_url:
        raise ValueError("SUBQ_BASE_URL is not set; see .env.example")

    return OpenAICompatibleClient(
        model=resolved_model,
        base_url=resolved_base_url,
        api_key=resolved_key,
        pricing=pricing,
        # Savant serves temperature=1; send it explicitly rather than relying
        # on the provider's default.
        temperature=1.0 if temperature is None else temperature,
        timeout=timeout,
        max_retries=max_retries,
    )
