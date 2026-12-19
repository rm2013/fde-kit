"""Deterministic offline model: replays recorded answers.

This is a plumbing check, not model evidence. It exists so the full pipeline -
packet, contract, rules, grounding, gate, scorecard - runs with no endpoint, no
key and no PHI, and so the demo is portable to a customer laptop.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from fde_kit.kernel.models import Completion, Usage
from fde_kit.kernel.tokens import estimate_messages, estimate_tokens


class OfflineExhausted(RuntimeError):
    """The script ran out of recorded answers."""


class ScriptedClient:
    def __init__(self, responses: Sequence[str]) -> None:
        if not responses:
            raise ValueError("ScriptedClient needs at least one response")
        self._responses = list(responses)
        self._index = 0

    @classmethod
    def from_file(cls, path: str | Path) -> ScriptedClient:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload = payload.get("responses")
        if not isinstance(payload, list) or not payload:
            raise ValueError(
                f"{path}: expected a non-empty list, or an object with a 'responses' list"
            )
        responses: list[str] = []
        for item in payload:
            responses.append(item if isinstance(item, str) else json.dumps(item))
        return cls(responses)

    @property
    def remaining(self) -> int:
        return len(self._responses) - self._index

    def complete(
        self, messages: Sequence[dict[str, str]], *, max_tokens: int = 16000
    ) -> Completion:
        if self._index >= len(self._responses):
            raise OfflineExhausted(
                "the offline script has no recorded answer left; "
                "add one to the fixture or reduce the number of calls"
            )
        text = self._responses[self._index]
        self._index += 1
        return Completion(
            text=text,
            usage=Usage(
                input_tokens=estimate_messages(list(messages)),
                output_tokens=estimate_tokens(text),
                simulated=True,
            ),
        )
