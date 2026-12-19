from __future__ import annotations

from pathlib import Path

from fde_kit.delivery.adoption import build_adoption_report
from fde_kit.delivery.kit import render_template, scaffold, template_names
from fde_kit.hitl.queue import ReviewQueue, Verdict
from fde_kit.kernel.models import Citation, Finding, GateDecision, RunRecord


def test_delivery_kit_has_the_practice_templates() -> None:
    names = template_names()
    assert names == [
        "context_inventory.md",
        "discovery_kit.md",
        "engagement_30_60_90.md",
        "field_notes.md",
    ]


def test_render_template_substitutes_the_engagement() -> None:
    rendered = render_template("discovery_kit", engagement="acme-payer")
    assert "# Discovery kit - acme-payer" in rendered
    assert "$engagement" not in rendered


def test_scaffold_writes_once_and_respects_force(tmp_path: Path) -> None:
    written = scaffold(tmp_path, engagement="acme")
    assert len(written) == 4
    first = (tmp_path / "docs" / "discovery_kit.md").read_text(encoding="utf-8")
    assert "acme" in first

    marker = tmp_path / "docs" / "discovery_kit.md"
    marker.write_text("edited", encoding="utf-8")
    assert scaffold(tmp_path, engagement="acme") == []
    assert marker.read_text(encoding="utf-8") == "edited"

    rewritten = scaffold(tmp_path, engagement="acme", force=True)
    assert len(rewritten) == 4
    assert "acme" in marker.read_text(encoding="utf-8")


def test_adoption_report_counts_runs_and_verdicts() -> None:
    queue = ReviewQueue()
    finding = Finding(
        id="F-1",
        title="t",
        citations=[Citation(doc_id="DOC-001", quote="q")],
    )
    queue.submit(finding, GateDecision(required=True, detail="low_confidence"))
    queue.decide("F-1", Verdict.APPROVED, reviewer="ana")

    records = [
        RunRecord(engagement="example", metadata={"workflow": "engagement"}, findings=[finding])
    ]
    report = build_adoption_report(records, queue)

    assert report.runs == 1
    assert report.findings == 1
    assert report.workflows == {"engagement": 1}
    assert report.verdicts == {"approved": 1}
    assert report.review_pending == 0
    assert "| Runs | 1 |" in report.to_markdown()
    assert "| approved | 1 |" in report.to_markdown()
