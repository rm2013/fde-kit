"""Token estimation shared by the context and gateway bricks.

This is a characters-per-token approximation, never billed usage. Real usage
comes from the provider response; anything computed here must not be reported
as model evidence.
"""

from __future__ import annotations

CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // CHARS_PER_TOKEN)


def estimate_messages(messages: list[dict[str, str]]) -> int:
    return sum(estimate_tokens(message.get("content", "")) for message in messages)
