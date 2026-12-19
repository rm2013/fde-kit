"""Context budget: size and price a request BEFORE promising anything.

This is the code behind the FDE practice artifact ``context_inventory.md`` and
the ``context_budget`` tool: how big is the corpus, how much of it is a stable
cacheable prefix, and does it fit the deployment's window.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ContextBudget:
    max_tokens: int
    reserve_output_tokens: int = 0
    sections: dict[str, int] = field(default_factory=dict)

    @property
    def usable(self) -> int:
        return max(self.max_tokens - self.reserve_output_tokens, 0)

    def fits(self, tokens: int) -> bool:
        return tokens <= self.usable

    def remaining(self, tokens: int) -> int:
        return self.usable - tokens

    def report(self, tokens: int) -> dict[str, object]:
        return {
            "max_tokens": self.max_tokens,
            "reserve_output_tokens": self.reserve_output_tokens,
            "usable_tokens": self.usable,
            "used_tokens": tokens,
            "remaining_tokens": self.remaining(tokens),
            "fits": self.fits(tokens),
            "sections": dict(self.sections),
        }
