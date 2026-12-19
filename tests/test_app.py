from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from fde_kit.app import build_app
from fde_kit.grounding.policy import GroundingPolicy
from fde_kit.kernel.manifest import load_manifest
from fde_kit.kernel.models import (
    AccessLevel,
    Completion,
    FindingSource,
    GateReason,
    RunRecord,
    Usage,
)
from fde_kit.rules.engine import RuleEngine

ENGAGEMENT = Path(__file__).resolve().parents[1] / "engagements" / "example-audit"


def test_manifest_resolves_paths_relative_to_its_directory() -> None:
    manifest = load_manifest(ENGAGEMENT)
    assert manifest.name == "example-audit"
    assert manifest.corpus.path == ENGAGEMENT / "data" / "corpus"
    assert manifest.model.fixture == ENGAGEMENT / "fixtures" / "offline_audit.json"
    assert manifest.evals is not None
    assert manifest.evals.golden == ENGAGEMENT / "evals" / "golden.json"


def test_example_engagement_end_to_end() -> None:
    app = build_app(ENGAGEMENT)
    result = app.audit()
    record = result.record

    assert [finding.id for finding in record.findings] == [
        "F-1",
        "F-2",
        "F-3",
        "RULE-crossdoc.retained-02-vendor-addendum",
        "RULE-forbidden.auto_approved-02-vendor-addendum-1",
    ]
    assert record.rule_errors == []

    assert record.grounding.citations == 7
    assert record.grounding.valid == 6
    assert record.grounding.validity == pytest.approx(0.8571)
    assert record.grounding.no_citation_findings == 0

    assert record.gates["F-1"].required is False
    assert record.gates["F-2"].reasons == [GateReason.LOW_CONFIDENCE]
    assert record.gates["F-3"].reasons == [GateReason.UNGROUNDED_CITATION]
    assert [finding.id for finding in record.review_required()] == ["F-2", "F-3"]

    assert record.usage.simulated is True
    assert record.metadata["stable_prefix_tokens"] > 0

    scorecard = app.score(result)
    assert scorecard is not None
    assert scorecard.metrics["recall"] == 1.0
    assert scorecard.metrics["precision"] == pytest.approx(0.6)
    assert scorecard.metrics["citation_grounding"] == pytest.approx(0.8571)
    assert scorecard.metrics["f1"] == pytest.approx(0.75)
    assert any("not model evidence" in note for note in scorecard.notes)


def test_exports_render_the_run() -> None:
    app = build_app(ENGAGEMENT)
    result = app.audit()
    markdown = app.export(result, "markdown")
    assert "Retention mismatch" in markdown
    assert "## Findings" in markdown
    payload = json.loads(app.export(result, "json"))
    assert payload["engagement"] == "example-audit"
    assert len(payload["findings"]) == 5
    with pytest.raises(KeyError, match="unknown export format"):
        app.export(result, "pdf")


def test_rbac_limits_what_the_packet_contains() -> None:
    app = build_app(ENGAGEMENT)
    result = app.audit(max_access=AccessLevel.INTERNAL)
    assert set(result.context.units) == {"DOC-001", "01-security-policy"}
    assert "Vendor Addendum" not in result.context.messages[1]["content"]


class _BrokenRule:
    rule_id = "broken.rule"

    def evaluate(self, documents, findings):  # type: ignore[no-untyped-def]
        raise RuntimeError("boom")


def test_rule_errors_force_every_finding_through_review() -> None:
    app = build_app(ENGAGEMENT)
    broken = replace(app, rules=RuleEngine([_BrokenRule()]))
    record = broken.audit().record
    assert record.rule_errors == ["broken.rule: RuntimeError: boom"]
    assert all(decision.required for decision in record.gates.values())
    assert all(
        GateReason.RULE_ERROR in decision.reasons for decision in record.gates.values()
    )


def test_offline_client_exhaustion_is_explicit() -> None:
    app = build_app(ENGAGEMENT)
    app.audit()
    with pytest.raises(Exception, match="no recorded answer left"):
        app.audit()


MIXED_GROUNDING = json.dumps(
    {
        "findings": [
            {
                "id": "F-MIX",
                "title": "Mixed evidence",
                "confidence": 0.9,
                "citations": [
                    {
                        "doc_id": "DOC-001",
                        "quote": (
                            "Audit evidence and security records are retained for 7 years "
                            "after the end of the fiscal year."
                        ),
                    },
                    {"doc_id": "DOC-001", "quote": "This quote was never in the document."},
                ],
            }
        ]
    }
)


class _StaticClient:
    def __init__(self, text: str) -> None:
        self.text = text

    def complete(
        self, messages: Sequence[dict[str, str]], *, max_tokens: int = 16000
    ) -> Completion:
        return Completion(
            text=self.text,
            usage=Usage(input_tokens=10, output_tokens=5, simulated=True),
        )


def test_per_role_policy_only_gates_load_bearing_failures() -> None:
    def record(policy: GroundingPolicy | None) -> RunRecord:
        app = replace(build_app(ENGAGEMENT), client=_StaticClient(MIXED_GROUNDING))
        app = replace(app, grounding_policy=policy)
        return app.audit().record

    strict = record(None)
    assert strict.gates["F-MIX"].required is True
    assert GateReason.UNGROUNDED_CITATION in strict.gates["F-MIX"].reasons

    per_role = record(GroundingPolicy())
    assert per_role.gates["F-MIX"].required is False
    assessment = per_role.metadata["grounding_policy"]
    assert assessment is not None
    assert assessment["findings"][0]["status"] == "partial"


def test_packet_strategy_comes_from_the_manifest() -> None:
    manifest = load_manifest(ENGAGEMENT)
    rag = manifest.model_copy(
        update={"packet": manifest.packet.model_copy(update={"strategy": "rag"})}
    )
    app = build_app(rag)
    result = app.audit()
    assert "<excerpt" in result.context.messages[1]["content"]
    assert result.context.stable_prefix_tokens == result.context.section_tokens["system"]


def test_unknown_packet_strategy_is_rejected() -> None:
    manifest = load_manifest(ENGAGEMENT)
    bad = manifest.model_copy(
        update={"packet": manifest.packet.model_copy(update={"strategy": "bogus"})}
    )
    with pytest.raises(ValueError, match="packet strategy"):
        build_app(bad)


def test_grounding_policy_is_a_validated_manifest_option() -> None:
    manifest = load_manifest(ENGAGEMENT)
    per_role = manifest.model_copy(
        update={"gate": manifest.gate.model_copy(update={"grounding_policy": "per_role"})}
    )
    assert build_app(per_role).grounding_policy is not None

    bogus = manifest.model_copy(
        update={"gate": manifest.gate.model_copy(update={"grounding_policy": "bogus"})}
    )
    with pytest.raises(ValueError, match="grounding policy"):
        build_app(bogus)


def test_eval_sources_can_restrict_scoring_to_model_findings() -> None:
    app = build_app(ENGAGEMENT)
    result = app.audit()
    assert app.manifest.evals is not None
    evals = app.manifest.evals.model_copy(update={"sources": [FindingSource.MODEL]})
    filtered = replace(app, manifest=app.manifest.model_copy(update={"evals": evals}))

    card = filtered.score(result)
    assert card is not None
    assert card.metrics["recall"] == pytest.approx(0.6667)
    assert card.metrics["precision"] == pytest.approx(0.6667)
    assert card.metrics["citation_grounding"] == pytest.approx(0.75)
