from __future__ import annotations

from pathlib import Path

import pytest

from fde_kit.context.budget import ContextBudget
from fde_kit.context.contract import JsonFindingsContract, OutputContractError, extract_json_object
from fde_kit.context.ingest import DirectoryCorpus
from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.context.rbac import filter_by_access, strictest_access
from fde_kit.kernel.models import AccessLevel, Citation

ENGAGEMENT = Path(__file__).resolve().parents[1] / "engagements" / "example-audit"
CORPUS = ENGAGEMENT / "data" / "corpus"


def test_directory_corpus_loads_in_path_order_with_access_map() -> None:
    corpus = DirectoryCorpus(
        CORPUS,
        access_map={
            "02-vendor-addendum.md": AccessLevel.CONFIDENTIAL,
            "03-board-minutes.md": AccessLevel.RESTRICTED,
        },
    )
    documents = corpus.load()
    assert [doc.id for doc in documents] == [
        "01-security-policy",
        "02-vendor-addendum",
        "03-board-minutes",
    ]
    assert documents[0].title == "Information Security Policy"
    assert documents[1].access is AccessLevel.CONFIDENTIAL
    assert documents[2].source == "03-board-minutes.md"


def test_directory_corpus_rejects_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no documents"):
        DirectoryCorpus(tmp_path).load()
    with pytest.raises(NotADirectoryError):
        DirectoryCorpus(tmp_path / "missing").load()


def test_rbac_filter_and_strictest_access() -> None:
    documents = DirectoryCorpus(
        CORPUS,
        access_map={
            "02-vendor-addendum.md": AccessLevel.CONFIDENTIAL,
            "03-board-minutes.md": AccessLevel.RESTRICTED,
        },
    ).load()

    visible = filter_by_access(documents, AccessLevel.INTERNAL)
    assert [doc.id for doc in visible] == ["01-security-policy"]

    mixed = [
        Citation(doc_id="01-security-policy", quote="x"),
        Citation(doc_id="03-board-minutes", quote="y"),
    ]
    assert strictest_access(mixed, documents) is AccessLevel.RESTRICTED
    unknown = [Citation(doc_id="unknown", quote="x")]
    assert strictest_access(unknown, documents) is AccessLevel.RESTRICTED
    assert strictest_access([], documents) is AccessLevel.RESTRICTED


def _builder() -> FullContextPacketBuilder:
    return FullContextPacketBuilder(system_prompt="system")


def test_packet_builder_marks_units_and_keeps_request_last() -> None:
    documents = DirectoryCorpus(CORPUS).load()
    context = _builder().build(documents, "Find issues", order="prefix_first")

    assert context.messages[0] == {"role": "system", "content": "system"}
    body = context.messages[1]["content"]
    assert body.index("<document") < body.index("<request>")
    assert 'id="DOC-001"' in body
    assert 'corpus_id="01-security-policy"' in body
    assert context.units["DOC-001"] == documents[0].text
    assert context.units["01-security-policy"] == documents[0].text
    assert context.stable_prefix_tokens > 0
    assert context.tokens == sum(context.section_tokens.values())


def test_packet_builder_request_first_is_less_cacheable() -> None:
    documents = DirectoryCorpus(CORPUS).load()
    prefix = _builder().build(documents, "q", order="prefix_first")
    request_first = _builder().build(documents, "q", order="request_first")
    assert request_first.messages[1]["content"].startswith("<request>")
    assert request_first.stable_prefix_tokens < prefix.stable_prefix_tokens


def test_packet_builder_rejects_bad_input() -> None:
    documents = DirectoryCorpus(CORPUS).load()
    with pytest.raises(ValueError, match="order"):
        _builder().build(documents, "q", order="middle")
    with pytest.raises(ValueError, match="empty corpus"):
        _builder().build([], "q")


def test_context_budget_report() -> None:
    budget = ContextBudget(max_tokens=1000, reserve_output_tokens=200, sections={"docs": 500})
    assert budget.usable == 800
    assert budget.fits(800)
    assert not budget.fits(801)
    assert budget.remaining(300) == 500
    report = budget.report(300)
    assert report["fits"] is True
    assert report["sections"] == {"docs": 500}


def test_json_contract_parses_fenced_output() -> None:
    text = '```json\n{"findings": [{"id": "F-1", "title": "t", "confidence": 0.5}]}\n```'
    findings = JsonFindingsContract().parse(text)
    assert [finding.id for finding in findings] == ["F-1"]
    assert findings[0].confidence == 0.5


def test_json_contract_surfaces_malformed_findings_instead_of_dropping_them() -> None:
    text = '{"findings": [{"summary": "no id or title"}, {"id": "F-2", "title": "ok"}]}'
    findings = JsonFindingsContract().parse(text)
    assert [finding.id for finding in findings] == ["MALFORMED-1", "F-2"]
    assert findings[0].confidence == 0.0
    assert findings[0].metadata["error"]
    with pytest.raises(OutputContractError, match="invalid"):
        JsonFindingsContract(strict=True).parse(text)


def test_json_contract_rejects_non_object_payloads() -> None:
    with pytest.raises(OutputContractError, match="no JSON object"):
        JsonFindingsContract().parse("no json here")
    with pytest.raises(OutputContractError, match="findings"):
        JsonFindingsContract().parse('{"other": []}')
    assert extract_json_object('prefix {"a": 1} suffix') == {"a": 1}
