"""Rule engine: run deterministic checks and never let one crash the audit.

A failing rule is recorded, not swallowed. The application turns rule errors
into a HITL gate reason on every finding, so a broken rule can never make a
result look auto-clearable.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from fde_kit.kernel.contracts import Rule
from fde_kit.kernel.models import Document, Finding


@dataclass(frozen=True)
class RuleRun:
    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


class RuleEngine:
    def __init__(self, rules: Sequence[Rule]) -> None:
        self._rules = list(rules)

    @property
    def rule_ids(self) -> list[str]:
        return [rule.rule_id for rule in self._rules]

    def run(self, documents: Sequence[Document], findings: Sequence[Finding]) -> RuleRun:
        produced: list[Finding] = []
        errors: list[str] = []
        for rule in self._rules:
            try:
                produced.extend(rule.evaluate(documents, findings))
            except Exception as exc:  # a broken rule must not take down the audit
                errors.append(f"{rule.rule_id}: {type(exc).__name__}: {exc}")
        return RuleRun(findings=produced, errors=errors)
