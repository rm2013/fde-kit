"""The human review queue.

A small state machine with an append-only event log: a terminal verdict cannot
be overwritten, and every action records who did it and when. Persistence is
deliberately out of scope for v0.1; the queue serializes to plain dicts so an
engagement can store it however it wants.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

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
                rows.append(
                    {
                        "finding_id": finding_id,
                        "at": event.at.isoformat(),
                        "actor": event.actor,
                        "action": event.action,
                        "note": event.note,
                    }
                )
        return sorted(rows, key=lambda row: str(row["at"]))


def now() -> datetime:
    return datetime.now(UTC)
