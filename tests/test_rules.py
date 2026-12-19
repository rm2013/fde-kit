from __future__ import annotations

from decimal import Decimal

import pytest

from fde_kit.kernel.models import Document, Finding
from fde_kit.rules.builtin import CrossDocumentNumberRule, ForbiddenPatternRule
from fde_kit.rules.engine import RuleEngine
from fde_kit.rules.money import as_money, percent
from fde_kit.synth.generators import retention_corpus, scale_corpus


def test_cross_document_rule_flags_the_minority_value_with_verbatim_evidence() -> None:
    documents = retention_corpus(years=7, conflicting_years=3)
    findings = CrossDocumentNumberRule(label="retained", title="Retention").evaluate(documents, [])
    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_id == "crossdoc.retained"
    assert finding.metadata == {"observed_days": 1095, "majority_days": 2555}
    assert [citation.doc_id for citation in finding.citations] == [
        "vendor_addendum",
        "policy_security",
    ]
    for citation in finding.citations:
        source = next(doc.text for doc in documents if doc.id == citation.doc_id)
        assert citation.quote in source


def test_cross_document_rule_is_silent_when_values_agree() -> None:
    documents = retention_corpus(years=7, conflicting_years=7)
    assert CrossDocumentNumberRule(label="retained").evaluate(documents, []) == []


def test_forbidden_pattern_rule_cites_the_matching_line() -> None:
    documents = retention_corpus()
    findings = ForbiddenPatternRule(
        "auto-approved", reason="Access requests must not be auto-approved."
    ).evaluate(documents, [])
    assert len(findings) == 1
    assert findings[0].citations[0].doc_id == "vendor_addendum"
    assert "auto-approved" in findings[0].citations[0].quote


class _BrokenRule:
    rule_id = "broken.rule"

    def evaluate(self, documents, findings):  # type: ignore[no-untyped-def]
        raise RuntimeError("boom")


class _GoodRule:
    rule_id = "good.rule"

    def evaluate(self, documents, findings):  # type: ignore[no-untyped-def]
        return [Finding(id="R-1", title="always", confidence=1.0)]


def test_rule_engine_records_failures_and_still_runs_other_rules() -> None:
    engine = RuleEngine([_BrokenRule(), _GoodRule()])
    result = engine.run([], [])
    assert not result.ok
    assert result.errors == ["broken.rule: RuntimeError: boom"]
    assert [finding.id for finding in result.findings] == ["R-1"]
    assert engine.rule_ids == ["broken.rule", "good.rule"]


def test_money_helpers_use_decimal() -> None:
    assert as_money("1.005") == Decimal("1.01")
    assert as_money(2) == Decimal("2.00")
    assert percent(Decimal("25"), Decimal("200")) == Decimal("12.50")
    with pytest.raises(ValueError):
        as_money("not money")
    with pytest.raises(ZeroDivisionError):
        percent(Decimal("1"), Decimal("0"))


def test_scale_corpus_reaches_the_target_size() -> None:
    documents = scale_corpus(2_000, docs=2)
    total = sum(len(doc.text) // 4 for doc in documents)
    assert total >= 2_000
    assert all(isinstance(doc, Document) for doc in documents)
    with pytest.raises(ValueError):
        scale_corpus(0)
