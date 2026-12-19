"""Client for any OpenAI-compatible chat-completions endpoint.

The transport is isolated here so tests and demos can swap in the offline
client without touching a workflow. ``openai`` is imported lazily: offline mode
does not need it installed.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

from fde_kit.gateway.pricing import Pricing, priced_usage
from fde_kit.kernel.models import Completion


class EmptyCompletion(RuntimeError):
    """The provider returned no visible text (reasoning may have eaten the cap)."""


class OpenAICompatibleClient:
    def __init__(
        self,
        *,
        model: str,
        pricing: Pricing,
        base_url: str | None = None,
        api_key: str | None = None,
        temperature: float | None = None,
        timeout: float = 900.0,
        max_retries: int = 2,
    ) -> None:
        from openai import OpenAI

        self.model = model
        self.pricing = pricing
        self.temperature = temperature
        self._client = OpenAI(
            base_url=base_url,
            api_key=api_key or "not-needed",
            timeout=timeout,
            max_retries=max_retries,
        )

    def complete(
        self, messages: Sequence[dict[str, str]], *, max_tokens: int = 16000
    ) -> Completion:
        started = time.perf_counter()
        kwargs: dict[str, Any] = {
            "model": self.model,
            # Our protocol keeps messages as plain dicts to stay provider-agnostic.
            "messages": list(messages),
            "max_tokens": max_tokens,
        }
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        response = self._client.chat.completions.create(**kwargs)
        latency_ms = (time.perf_counter() - started) * 1000

        choice = response.choices[0]
        text = (choice.message.content or "").strip()
        if not text:
            raise EmptyCompletion(
                f"empty answer (finish_reason={choice.finish_reason}); "
                "reasoning tokens share max_tokens, so raise the cap"
            )

        raw_usage: Any = response.usage
        input_tokens = int(getattr(raw_usage, "prompt_tokens", 0) or 0)
        output_tokens = int(getattr(raw_usage, "completion_tokens", 0) or 0)
        details = getattr(raw_usage, "prompt_tokens_details", None)
        cached_tokens = int(getattr(details, "cached_tokens", 0) or 0)

        return Completion(
            text=text,
            usage=priced_usage(
                input_tokens=input_tokens,
                cached_tokens=cached_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                pricing=self.pricing,
            ),
        )
