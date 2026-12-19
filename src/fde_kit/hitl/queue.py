"""The human review queue.

A small state machine with an append-only event log: a terminal verdict cannot
be overwritten, and every action records who did it and when. Persistence is
deliberately out of scope for v0.1; the queue serializes to plain dicts so an
engagement can store it however it wants.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from fde_kit.kernel.models import Finding, GateDecision


class Verdict(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    TICKETED = "ticketed"
    NEEDS_INFO = "needs_info"


TERMINAL = frozenset({Verdict.APPROVED, Verdict.REJECTED, Verdict.TICKETED})


class IllegalTransition(RuntimeError):
    pass


@dataclass(frozen=True)
class ReviewEvent:
    at: datetime
    actor: str
    action: str
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "at": self.at.isoformat(),
            "actor": self.actor,
            "action": self.action,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> ReviewEvent:
        return cls(
            at=datetime.fromisoformat(str(payload["at"])),
            actor=str(payload["actor"]),
            action=str(payload["action"]),
            note=str(payload.get("note", "")),
        )


@dataclass
class ReviewItem:
    finding: Finding
    decision: GateDecision
    verdict: Verdict | None = None
    reviewer: str | None = None
    note: str = ""
    events: list[ReviewEvent] = field(default_factory=list)

    @property
    def status(self) -> str:
        return self.verdict.value if self.verdict else "pending"

    @property
    def open(self) -> bool:
        return self.verdict not in TERMINAL

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding": self.finding.model_dump(mode="json"),
            "decision": self.decision.model_dump(mode="json"),
            "verdict": self.verdict.value if self.verdict else None,
            "reviewer": self.reviewer,
            "note": self.note,
            "events": [event.to_dict() for event in self.events],
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> ReviewItem:
        raw_verdict = payload.get("verdict")
        return cls(
            finding=Finding.model_validate(payload["finding"]),
            decision=GateDecision.model_validate(payload["decision"]),
            verdict=Verdict(str(raw_verdict)) if raw_verdict else None,
            reviewer=str(payload["reviewer"]) if payload.get("reviewer") else None,
            note=str(payload.get("note", "")),
            events=[ReviewEvent.from_dict(raw) for raw in payload.get("events", [])],
        )


class ReviewQueue:
    def __init__(self) -> None:
        self._items: dict[str, ReviewItem] = {}

    def submit(self, finding: Finding, decision: GateDecision) -> ReviewItem:
        if finding.id in self._items:
            raise ValueError(f"finding {finding.id!r} is already in the queue")
        item = ReviewItem(finding=finding, decision=decision)
        item.events.append(
            ReviewEvent(now(), actor="system", action="submitted", note=decision.detail)
        )
        self._items[finding.id] = item
        return item

    def get(self, finding_id: str) -> ReviewItem:
        try:
            return self._items[finding_id]
        except KeyError:
            raise KeyError(f"finding {finding_id!r} is not in the queue") from None

    def pending(self) -> list[ReviewItem]:
        return [item for item in self._items.values() if item.open]

    def decide(
        self,
        finding_id: str,
        verdict: Verdict,
        *,
        reviewer: str,
        note: str = "",
    ) -> ReviewItem:
        item = self.get(finding_id)
        if not item.open:
            raise IllegalTransition(
                f"finding {finding_id!r} already has terminal verdict {item.verdict}"
            )
        if not reviewer.strip():
            raise ValueError("a reviewer name is required")
        item.verdict = verdict
        item.reviewer = reviewer
        item.note = note
        item.events.append(ReviewEvent(now(), actor=reviewer, action=verdict.value, note=note))
        return item

    def audit_log(self) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for finding_id, item in self._items.items():
            for event in item.events:
                rows.append({"finding_id": finding_id, **event.to_dict()})
        return sorted(rows, key=lambda row: str(row["at"]))

    def to_dict(self) -> dict[str, Any]:
        return {"items": [item.to_dict() for item in self._items.values()]}

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> ReviewQueue:
        queue = cls()
        for raw in payload.get("items", []):
            item = ReviewItem.from_dict(raw)
            queue._items[item.finding.id] = item
        return queue


def now() -> datetime:
    return datetime.now(UTC)
