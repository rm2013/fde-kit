from __future__ import annotations

import pytest

from fde_kit.evals.golden import EvalSample, GoldenIssue, GoldenSet, match_findings
from fde_kit.evals.metrics import compute_metrics
from fde_kit.evals.scorecard import Scorecard
from fde_kit.kernel.models import Citation, Finding, GroundingIssue, GroundingReport


def _finding(finding_id: str, title: str, *, docs: tuple[str, ...] = ()) -> Finding:
    return Finding(
        id=finding_id,
        title=title,
        citations=[Citation(doc_id=doc, quote="q") for doc in docs],
    )


GOLDEN = GoldenSet(
    case_id="c1",
    issues=[
        GoldenIssue(id="G-1", title_keywords=["retention"], required_docs=["DOC-001"]),
        GoldenIssue(id="G-2", title_keywords=["board"]),
    ],
)


def test_golden_matching_requires_keyword_and_required_document() -> None:
    issue = GOLDEN.issues[0]
    assert issue.matches(_finding("F-1", "Retention mismatch", docs=("DOC-001",)))
    assert not issue.matches(_finding("F-1", "Retention mismatch", docs=("DOC-002",)))
    assert not issue.matches(_finding("F-1", "Something else", docs=("DOC-001",)))
    assert issue.matches(Finding(id="G-1", title="anything"))


def test_a_golden_issue_with_no_criteria_matches_only_by_id() -> None:
    issue = GoldenIssue(id="G-X")
    assert issue.matches(Finding(id="G-X", title="anything"))
    assert not issue.matches(Finding(id="F-1", title="anything"))


def test_match_findings_is_one_to_one_and_greedy() -> None:
    findings = [
        _finding("F-1", "Retention mismatch", docs=("DOC-001",)),
        _finding("F-2", "Board minutes issue"),
        _finding("F-3", "Unrelated"),
    ]
    result = match_findings(findings, GOLDEN)
    assert result.pairs == [("F-1", "G-1"), ("F-2", "G-2")]
    assert result.unmatched_findings == ["F-3"]
    assert result.unmatched_issues == []

    duplicate = [
        _finding("F-1", "Retention", docs=("DOC-001",)),
        _finding("F-2", "Retention again", docs=("DOC-001",)),
    ]
    assert len(match_findings(duplicate, GOLDEN).pairs) == 1


def test_metrics_and_not_applicable() -> None:
    sample = EvalSample(
        case_id="c1",
        findings=[
            _finding("F-1", "Retention mismatch", docs=("DOC-001",)),
            _finding("F-2", "Board minutes issue"),
            _finding("F-3", "Unrelated"),
        ],
        golden=GOLDEN,
        grounding=GroundingReport(
            citations=2,
            valid=1,
            issues=[GroundingIssue(finding_id="F-3", doc_id="x", reason="not found")],
        ),
    )
    metrics = compute_metrics(sample, ["recall", "precision", "f1", "citation_grounding"])
    assert metrics["recall"] == 1.0
    assert metrics["precision"] == pytest.approx(0.6667)
    assert metrics["f1"] == pytest.approx(0.8)
    assert metrics["citation_grounding"] == 0.5

    empty = EvalSample(case_id="c2", golden=GoldenSet())
    none_metrics = compute_metrics(empty, ["recall", "precision", "f1", "citation_grounding"])
    assert none_metrics == {
        "recall": None,
        "precision": None,
        "f1": None,
        "citation_grounding": None,
    }


def test_scorecard_rendering() -> None:
    card = Scorecard(
        engagement="example",
        metrics={"recall": 1.0, "precision": None},
        notes=["offline run"],
    )
    markdown = card.to_markdown()
    assert "| recall | 1.000 |" in markdown
    assert "| precision | n/a |" in markdown
    assert "- offline run" in markdown
    assert '"engagement":"example"' in card.to_json().replace(" ", "")
