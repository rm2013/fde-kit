"""Reference rule bricks.

Both rules are generic and configured from a manifest, which is the point:
an engagement adds options, not a new class. Every finding carries a verbatim
quote from the document it accuses, so the grounding verifier can check it like
any model citation.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence

from fde_kit.kernel.models import Citation, Document, Finding, FindingSource, Severity

_UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}


class CrossDocumentNumberRule:
    """Flag a metric stated with different values in different documents.

    It compares normalized durations (days), not intent: a divergence may be a
    genuine scope difference. That is why the finding says "confirm whether the
    scopes differ" and routes to a human instead of asserting a contradiction.
    """

    def __init__(
        self,
        label: str = "retention",
        *,
        rule_id: str | None = None,
        title: str | None = None,
        severity: Severity = Severity.HIGH,
        window: int = 80,
    ) -> None:
        self.label = label
        self.rule_id = rule_id or f"crossdoc.{label.lower().replace(' ', '_')}"
        self.title = title or label.title()
        self.severity = severity
        self.window = window

    def _pattern(self) -> re.Pattern[str]:
        return re.compile(
            rf"(?P<label>{re.escape(self.label)})"
            rf"[^.\n]{{0,{self.window}}}?"
            rf"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>day|week|month|year)s?",
            re.IGNORECASE,
        )

    def evaluate(self, documents: Sequence[Document], findings: Sequence[Finding]) -> list[Finding]:
        pattern = self._pattern()
        observations: dict[int, list[tuple[Document, str]]] = defaultdict(list)
        for doc in documents:
            for line in doc.text.splitlines():
                match = pattern.search(line)
                if not match:
                    continue
                days = int(float(match.group("value")) * _UNIT_DAYS[match.group("unit").lower()])
                observations[days].append((doc, line.strip()))

        if len(observations) <= 1:
            return []

        majority_days = max(observations, key=lambda days: (len(observations[days]), days))
        majority_doc, majority_quote = observations[majority_days][0]

        produced: list[Finding] = []
        for days, group in sorted(observations.items()):
            if days == majority_days:
                continue
            for doc, quote in group:
                produced.append(
                    Finding(
                        id=f"RULE-{self.rule_id}-{doc.id}",
                        title=f"{self.title} differs across documents",
                        summary=(
                            f"{doc.id} states {days} days for {self.label}, while "
                            f"{majority_doc.id} states {majority_days} days. "
                            "Confirm whether the scopes differ before treating this as a conflict."
                        ),
                        severity=self.severity,
                        confidence=1.0,
                        citations=[
                            Citation(doc_id=doc.id, quote=quote),
                            Citation(doc_id=majority_doc.id, quote=majority_quote),
                        ],
                        source=FindingSource.RULE,
                        rule_id=self.rule_id,
                        metadata={"observed_days": days, "majority_days": majority_days},
                    )
                )
        return produced


class ForbiddenPatternRule:
    """Flag a disallowed phrase, citing the exact line that contains it."""

    def __init__(
        self,
        pattern: str,
        *,
        rule_id: str | None = None,
        severity: Severity = Severity.HIGH,
        reason: str = "",
    ) -> None:
        self.pattern = pattern
        slug = re.sub(r"[^a-z0-9]+", "_", pattern.lower()).strip("_")
        self.rule_id = rule_id or f"forbidden.{slug}"
        self.severity = severity
        self.reason = reason
        self._regex = re.compile(pattern, re.IGNORECASE)

    def evaluate(self, documents: Sequence[Document], findings: Sequence[Finding]) -> list[Finding]:
        produced: list[Finding] = []
        for doc in documents:
            hits = 0
            for line in doc.text.splitlines():
                if not self._regex.search(line):
                    continue
                hits += 1
                produced.append(
                    Finding(
                        id=f"RULE-{self.rule_id}-{doc.id}-{hits}",
                        title=f"Disallowed pattern in {doc.id}",
                        summary=self.reason
                        or f"Matched /{self.pattern}/, which this engagement forbids.",
                        severity=self.severity,
                        confidence=1.0,
                        citations=[Citation(doc_id=doc.id, quote=line.strip())],
                        source=FindingSource.RULE,
                        rule_id=self.rule_id,
                    )
                )
        return produced
