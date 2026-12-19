"""The review gate.

Fail-closed by construction: a finding is auto-clear eligible only when every
configured condition is positively satisfied. Missing confidence always routes
to a human; a citation that failed grounding always routes to a human.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from fde_kit.kernel.models import Finding, GateDecision, GateReason, GroundingReport


class ReviewGate:
    def __init__(
        self,
        *,
        confidence_below: float = 0.8,
        impact_at_least: Decimal | None = None,
        impact_field: str = "impact_usd",
        require_citations: bool = True,
    ) -> None:
        if not 0.0 <= confidence_below <= 1.0:
            raise ValueError("confidence_below must be within [0, 1]")
        self.confidence_below = confidence_below
        self.impact_at_least = impact_at_least
        self.impact_field = impact_field
        self.require_citations = require_citations

    def route(self, finding: Finding, *, grounding: GroundingReport | None = None) -> GateDecision:
        reasons: list[GateReason] = []

        if self.require_citations and not finding.citations:
            reasons.append(GateReason.MISSING_CITATION)

        if finding.confidence is None:
            reasons.append(GateReason.MISSING_CONFIDENCE)
        elif finding.confidence < self.confidence_below:
            reasons.append(GateReason.LOW_CONFIDENCE)

        if grounding is not None and grounding.issues_for(finding.id):
            reasons.append(GateReason.UNGROUNDED_CITATION)

        if self.impact_at_least is not None:
            impact = self._impact(finding)
            if impact is None:
                reasons.append(GateReason.MISSING_IMPACT)
            elif impact >= self.impact_at_least:
                reasons.append(GateReason.HIGH_IMPACT)

        detail = ", ".join(reason.value for reason in reasons)
        return GateDecision(required=bool(reasons), reasons=reasons, detail=detail)

    def _impact(self, finding: Finding) -> Decimal | None:
        raw = finding.metadata.get(self.impact_field)
        if raw is None:
            return None
        try:
            value = Decimal(str(raw))
        except InvalidOperation:
            return None
        return value if value.is_finite() else None
