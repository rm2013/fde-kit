"""Token pricing and usage accounting.

The rates below are illustrative placeholders, not a quote. Replace them with
the engagement's contracted rates (or a provider config) before reporting cost.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from fde_kit.kernel.models import Usage


@dataclass(frozen=True)
class Pricing:
    """USD per million tokens."""

    input_per_million: Decimal
    cached_input_per_million: Decimal
    output_per_million: Decimal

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


# Illustrative only. The $0.40 / $0.04 / $1.20 split mirrors the showcase apps.
DEFAULT_PRICING = Pricing(
    input_per_million=Decimal("0.40"),
    cached_input_per_million=Decimal("0.04"),
    output_per_million=Decimal("1.20"),
)

# A long-context tier usually has its own rate card; keep a named slot for it.
SAVANT_PRICING = DEFAULT_PRICING

_PRICINGS: dict[str, Pricing] = {"default": DEFAULT_PRICING, "savant": SAVANT_PRICING}


def pricing_for(name: str) -> Pricing:
    try:
        return _PRICINGS[name]
    except KeyError:
        available = ", ".join(sorted(_PRICINGS))
        raise KeyError(f"unknown pricing {name!r}; available: {available}") from None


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
