from __future__ import annotations

from decimal import Decimal

import pytest

from fde_kit.hitl.gate import ReviewGate
from fde_kit.hitl.queue import IllegalTransition, ReviewQueue, Verdict
from fde_kit.kernel.models import (
    Citation,
    Finding,
    GateReason,
    GroundingIssue,
    GroundingReport,
)


def _finding(**overrides: object) -> Finding:
    data: dict[str, object] = {
        "id": "F-1",
        "title": "t",
        "confidence": 0.9,
        "citations": [Citation(doc_id="DOC-001", quote="q")],
    }
    data.update(overrides)
    return Finding.model_validate(data)


def test_gate_clears_a_well_evidenced_finding() -> None:
    decision = ReviewGate().route(_finding())
    assert decision.required is False
    assert decision.reasons == []


def test_gate_is_fail_closed() -> None:
    gate = ReviewGate(confidence_below=0.8)
    assert GateReason.LOW_CONFIDENCE in gate.route(_finding(confidence=0.79)).reasons
    assert GateReason.MISSING_CONFIDENCE in gate.route(_finding(confidence=None)).reasons
    assert GateReason.MISSING_CITATION in gate.route(_finding(citations=[])).reasons


def test_gate_flags_ungrounded_citations() -> None:
    report = GroundingReport(
        citations=1,
        valid=0,
        issues=[GroundingIssue(finding_id="F-1", doc_id="DOC-001", reason="not found")],
    )
    decision = ReviewGate().route(_finding(), grounding=report)
    assert decision.required is True
    assert decision.reasons == [GateReason.UNGROUNDED_CITATION]


def test_gate_impact_threshold_and_missing_impact() -> None:
    gate = ReviewGate(impact_at_least=Decimal("100000"))
    high = _finding(metadata={"impact_usd": "150000"})
    assert GateReason.HIGH_IMPACT in gate.route(high).reasons

    low = _finding(metadata={"impact_usd": 99999})
    assert GateReason.HIGH_IMPACT not in gate.route(low).reasons

    missing = _finding()
    assert GateReason.MISSING_IMPACT in gate.route(missing).reasons


def test_gate_rejects_invalid_threshold() -> None:
    with pytest.raises(ValueError, match="confidence_below"):
        ReviewGate(confidence_below=1.5)


def test_queue_lifecycle_and_audit_log() -> None:
    queue = ReviewQueue()
    finding = _finding()
    decision = ReviewGate().route(finding)
    item = queue.submit(finding, decision)
    assert item.status == "pending"
    assert [entry.finding.id for entry in queue.pending()] == ["F-1"]

    queue.decide("F-1", Verdict.NEEDS_INFO, reviewer="ana", note="need the exhibit")
    assert queue.get("F-1").open
    queue.decide("F-1", Verdict.APPROVED, reviewer="ana", note="exhibit received")
    assert queue.get("F-1").status == "approved"
    assert queue.pending() == []

    log = queue.audit_log()
    assert [row["action"] for row in log] == ["submitted", "needs_info", "approved"]
    assert log[-1]["actor"] == "ana"


def test_queue_rejects_illegal_transitions_and_duplicates() -> None:
    queue = ReviewQueue()
    finding = _finding()
    queue.submit(finding, ReviewGate().route(finding))
    with pytest.raises(ValueError, match="already in the queue"):
        queue.submit(finding, ReviewGate().route(finding))
    queue.decide("F-1", Verdict.REJECTED, reviewer="ana")
    with pytest.raises(IllegalTransition, match="terminal verdict"):
        queue.decide("F-1", Verdict.APPROVED, reviewer="ana")
    with pytest.raises(KeyError, match="not in the queue"):
        queue.decide("F-404", Verdict.APPROVED, reviewer="ana")


def test_queue_requires_a_reviewer() -> None:
    queue = ReviewQueue()
    finding = _finding()
    queue.submit(finding, ReviewGate().route(finding))
    with pytest.raises(ValueError, match="reviewer"):
        queue.decide("F-1", Verdict.APPROVED, reviewer="  ")
