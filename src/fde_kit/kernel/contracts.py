"""The eight protocols every FDE Kit brick implements.

A brick is any object that satisfies one of these protocols. Nothing in the
platform requires inheritance, so a brick can come from a domain package, a
customer repository, or a single function in an engagement folder.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable

from fde_kit.kernel.models import (
    BuiltContext,
    Completion,
    Document,
    Finding,
    GateDecision,
    GroundingReport,
    RunRecord,
)


@runtime_checkable
class CorpusSource(Protocol):
    """Loads the documents of one engagement."""

    def load(self) -> list[Document]: ...


class PacketBuilder(Protocol):
    """Turns documents plus a request into one model-ready context packet."""

    def build(
        self,
        documents: Sequence[Document],
        request: str,
        *,
        order: str = "prefix_first",
    ) -> BuiltContext: ...


class ModelClient(Protocol):
    """Calls a chat-completions model and reports usage."""

    def complete(
        self, messages: Sequence[dict[str, str]], *, max_tokens: int = 16000
    ) -> Completion: ...


class OutputContract(Protocol):
    """Parses raw model text into kernel findings, or raises a contract error."""

    def parse(self, text: str) -> list[Finding]: ...


class Rule(Protocol):
    """A deterministic check over the corpus and the model's findings."""

    rule_id: str

    def evaluate(
        self, documents: Sequence[Document], findings: Sequence[Finding]
    ) -> list[Finding]: ...


class Grounder(Protocol):
    """Verifies that every citation quote exists in the unit it names."""

    def verify(
        self, findings: Sequence[Finding], units: Mapping[str, str]
    ) -> GroundingReport: ...


class Gate(Protocol):
    """Decides whether a finding needs human review before it can be trusted."""

    def route(
        self, finding: Finding, *, grounding: GroundingReport | None = None
    ) -> GateDecision: ...


class Exporter(Protocol):
    """Renders an approved run artifact for delivery."""

    name: str

    def render(self, record: RunRecord) -> str: ...
