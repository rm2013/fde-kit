from __future__ import annotations

from pathlib import Path

import pytest

from fde_kit.hitl.queue import ReviewQueue, Verdict
from fde_kit.hitl.store import JsonStore, ReviewStore, RunStore
from fde_kit.kernel.models import Citation, Finding, GateDecision, RunRecord


def _record(run_id: str = "run-1") -> RunRecord:
    finding = Finding(
        id="F-1",
        title="t",
        confidence=0.5,
        citations=[Citation(doc_id="DOC-001", quote="q")],
    )
    return RunRecord(
        engagement="example",
        run_id=run_id,
        findings=[finding],
        gates={"F-1": GateDecision(required=True, detail="low_confidence")},
    )


def test_json_store_roundtrip_and_default(tmp_path: Path) -> None:
    store = JsonStore(tmp_path / "data.json")
    assert store.read("missing") == "missing"
    store.write({"a": [1, 2]})
    assert store.read(None) == {"a": [1, 2]}


def test_json_store_quarantines_corrupt_files(tmp_path: Path) -> None:
    path = tmp_path / "data.json"
    path.write_text("{not json", encoding="utf-8")
    assert JsonStore(path).read(None) is None
    assert not path.exists()
    assert list(tmp_path.glob("data.json.corrupt-*"))


def test_run_store_roundtrip_and_list(tmp_path: Path) -> None:
    store = RunStore(tmp_path / "runs")
    assert store.list() == []

    saved = store.save(_record())
    assert saved.name == "run-1.json"
    assert store.load("run-1").engagement == "example"
    assert [record.run_id for record in store.list()] == ["run-1"]

    with pytest.raises(KeyError, match="not found"):
        store.load("missing")
    with pytest.raises(ValueError, match="invalid run id"):
        store.load("../../etc/passwd")


def test_run_store_quarantines_invalid_records(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "broken.json").write_text('{"findings": 5}', encoding="utf-8")
    assert RunStore(runs).list() == []
    assert list(runs.glob("broken.json.corrupt-*"))


def test_review_store_roundtrip_preserves_events(tmp_path: Path) -> None:
    queue = ReviewQueue()
    finding = _record().findings[0]
    queue.submit(finding, GateDecision(required=True, detail="low_confidence"))
    queue.decide("F-1", Verdict.APPROVED, reviewer="ana", note="ok")

    store = ReviewStore(tmp_path / "reviews.json")
    store.save(queue)
    loaded = store.load()

    item = loaded.get("F-1")
    assert item.status == "approved"
    assert item.reviewer == "ana"
    assert item.note == "ok"
    assert [event.action for event in item.events] == ["submitted", "approved"]
    assert loaded.pending() == []


def test_review_store_missing_file_is_an_empty_queue(tmp_path: Path) -> None:
    queue = ReviewStore(tmp_path / "nothing.json").load()
    assert queue.pending() == []
