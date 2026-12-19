from __future__ import annotations

from fde_kit.grounding.normalize import normalize
from fde_kit.grounding.verifier import CitationVerifier
from fde_kit.kernel.models import Citation, Finding

UNITS = {
    "DOC-001": "Audit records are retained for 7 years.\nAccess is reviewed quarterly.",
    "policy": "The vendor must notify within 72 hours.",
}


def _finding(finding_id: str, *citations: Citation) -> Finding:
    return Finding(id=finding_id, title="t", citations=list(citations))


def test_normalize_folds_quotes_dashes_and_whitespace() -> None:
    assert normalize("  \u201cHello\u201d \u2014  world\n") == '"Hello" - world'


def test_verifier_accepts_verbatim_and_normalized_quotes() -> None:
    findings = [
        _finding(
            "F-1",
            Citation(doc_id="DOC-001", quote="Audit records are retained for 7 years."),
            Citation(doc_id="policy", quote="The vendor must  notify within 72 hours."),
        )
    ]
    report = CitationVerifier().verify(findings, UNITS)
    assert report.citations == 2
    assert report.valid == 2
    assert report.validity == 1.0
    assert report.issues == []


def test_verifier_reports_each_failure_without_repairing_it() -> None:
    findings = [
        _finding(
            "F-1",
            Citation(doc_id="DOC-001", quote="This sentence is not in the document."),
            Citation(doc_id="unknown", quote="anything"),
            Citation(doc_id="DOC-001", quote="   "),
        ),
        _finding("F-2"),
    ]
    report = CitationVerifier().verify(findings, UNITS)
    assert report.citations == 3
    assert report.valid == 0
    assert report.validity == 0.0
    assert report.no_citation_findings == 1
    assert report.hallucinated_citation_rate == 1.0
    reasons = [issue.reason for issue in report.issues]
    assert reasons == [
        "quote not found in document",
        "document id not in context",
        "empty quote",
    ]
    assert [issue.finding_id for issue in report.issues] == ["F-1", "F-1", "F-1"]
    assert len(report.issues_for("F-1")) == 3
    assert report.issues_for("F-2") == []


def test_verifier_with_no_citations_has_zero_validity() -> None:
    report = CitationVerifier().verify([_finding("F-1")], UNITS)
    assert report.citations == 0
    assert report.validity == 0.0
    assert report.hallucinated_citation_rate == 0.0
