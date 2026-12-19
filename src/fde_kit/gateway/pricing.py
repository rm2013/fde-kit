"""Token pricing and usage accounting.

Rates are engagement configuration, never code defaults: the manifest's
``model.pricing`` supplies them in USD per million tokens, so a customer's
contracted rates travel with the engagement that uses them. An unconfigured
rate is zero - an honest "unpriced" - rather than an invented number.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from fde_kit.kernel.models import Usage


@dataclass(frozen=True)
class Pricing:
    """USD per million tokens."""

    input_per_million: Decimal = Decimal("0")
    cached_input_per_million: Decimal = Decimal("0")
    output_per_million: Decimal = Decimal("0")

    @property
    def configured(self) -> bool:
        return bool(
            self.input_per_million or self.cached_input_per_million or self.output_per_million
        )

    def cost_usd(
        self, *, input_tokens: int, cached_tokens: int, output_tokens: int
    ) -> Decimal:
        cached = min(max(cached_tokens, 0), input_tokens)
        uncached = input_tokens - cached
        total = (
            uncached * self.input_per_million
            + cached * self.cached_input_per_million
            + output_tokens * self.output_per_million
        )
        return total / Decimal(1_000_000)


def priced_usage(
    *,
    input_tokens: int,
    cached_tokens: int,
    output_tokens: int,
    latency_ms: float,
    pricing: Pricing,
    simulated: bool = False,
) -> Usage:
    cached = min(max(cached_tokens, 0), input_tokens)
    cost = pricing.cost_usd(
        input_tokens=input_tokens, cached_tokens=cached, output_tokens=output_tokens
    )
    return Usage(
        input_tokens=input_tokens,
        cached_tokens=cached,
        output_tokens=output_tokens,
        latency_ms=round(latency_ms, 2),
        cost_usd=float(cost),
        simulated=simulated,
    )
