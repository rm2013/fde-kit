from __future__ import annotations

from fde_kit.grounding.policy import FindingGroundingStatus, GroundingPolicy
from fde_kit.kernel.models import Citation, CitationRole, Finding

UNITS = {
    "DOC-001": "The policy requires privileged access review every 90 days.",
    "DOC-002": "Vendor reviews happen every 180 days.",
}

VALID = Citation(doc_id="DOC-001", quote="review every 90 days")
INVALID = Citation(doc_id="DOC-002", quote="this sentence does not exist")


def _finding(*citations: Citation) -> Finding:
    return Finding(id="F-1", title="t", confidence=0.9, citations=list(citations))


def test_partial_grounding_with_a_verified_load_bearing_span_is_not_downgraded() -> None:
    assessment = GroundingPolicy().assess([_finding(VALID, INVALID)], UNITS)
    item = assessment.for_finding("F-1")
    assert item is not None
    assert item.status is FindingGroundingStatus.PARTIAL
    assert item.downgraded is False
    assert item.hallucinated_span_rate == 0.5
    assert assessment.downgraded_ids == set()
    assert assessment.report.citations == 2
    assert assessment.report.valid == 1


def test_no_verified_load_bearing_span_is_downgraded() -> None:
    assessment = GroundingPolicy().assess([_finding(INVALID)], UNITS)
    item = assessment.for_finding("F-1")
    assert item is not None
    assert item.status is FindingGroundingStatus.UNGROUNDED
    assert item.downgraded is True
    assert assessment.downgraded_ids == {"F-1"}


def test_a_claimed_contradiction_needs_a_verified_contradicting_span() -> None:
    contradicting_invalid = Citation(
        doc_id="DOC-002", quote="missing quote", role=CitationRole.CONTRADICTING
    )
    assessment = GroundingPolicy().assess([_finding(VALID, contradicting_invalid)], UNITS)
    item = assessment.for_finding("F-1")
    assert item is not None
    assert item.required_role is CitationRole.CONTRADICTING
    assert item.downgraded is True


def test_verified_contradiction_wins_over_a_bad_supporting_quote() -> None:
    contradicting_valid = Citation(
        doc_id="DOC-002", quote="every 180 days", role=CitationRole.CONTRADICTING
    )
    assessment = GroundingPolicy().assess([_finding(INVALID, contradicting_valid)], UNITS)
    item = assessment.for_finding("F-1")
    assert item is not None
    assert item.status is FindingGroundingStatus.PARTIAL
    assert item.downgraded is False


def test_context_only_and_uncited_findings_are_flagged_but_not_downgraded() -> None:
    context = Citation(doc_id="DOC-002", quote="nope", role=CitationRole.CONTEXT)
    assessment = GroundingPolicy().assess([_finding(context), _finding()], UNITS)
    assert assessment.for_finding("F-1").status is FindingGroundingStatus.CONTEXT_ONLY
    assert assessment.downgraded_ids == set()
    assert assessment.report.no_citation_findings == 1
