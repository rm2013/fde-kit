"""Adoption report: what the practice actually used, from runs and review state.

This is the artifact behind the FDE ritual "watch adoption after launch": how
many runs, on which workflows, how much review they generated, what people did
with it, and what it cost. It is a read-only projection - it never mutates the
stores.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from fde_kit.hitl.queue import ReviewQueue
from fde_kit.kernel.models import RunRecord

_VERDICT_ACTIONS = {"approved", "rejected", "ticketed", "needs_info"}


@dataclass(frozen=True)
class AdoptionReport:
    runs: int = 0
    findings: int = 0
    review_required: int = 0
    review_pending: int = 0
    cost_usd: float = 0.0
    simulated_runs: int = 0
    workflows: dict[str, int] = field(default_factory=dict)
    verdicts: dict[str, int] = field(default_factory=dict)
    by_day: dict[str, int] = field(default_factory=dict)

    def to_markdown(self) -> str:
        lines = [
            "# Adoption report",
            "",
            "| Measure | Value |",
            "| --- | --- |",
            f"| Runs | {self.runs} |",
            f"| Findings | {self.findings} |",
            f"| Review required | {self.review_required} |",
            f"| Review pending | {self.review_pending} |",
            f"| Cost (USD) | {self.cost_usd:.6f} |",
            f"| Offline/simulated runs | {self.simulated_runs} |",
        ]
        if self.workflows:
            lines += ["", "## Runs by workflow", "", "| Workflow | Runs |", "| --- | --- |"]
            lines += [f"| {name} | {count} |" for name, count in self.workflows.items()]
        if self.verdicts:
            lines += ["", "## Review verdicts", "", "| Verdict | Count |", "| --- | --- |"]
            lines += [f"| {name} | {count} |" for name, count in self.verdicts.items()]
        if self.by_day:
            lines += ["", "## Runs by day", "", "| Day | Runs |", "| --- | --- |"]
            lines += [f"| {day} | {count} |" for day, count in self.by_day.items()]
        return "\n".join(lines)


def build_adoption_report(
    records: Sequence[RunRecord], queue: ReviewQueue | None = None
) -> AdoptionReport:
    workflows = Counter(str(record.metadata.get("workflow", "engagement")) for record in records)
    by_day = Counter(record.created_at.date().isoformat() for record in records)

    verdicts: Counter[str] = Counter()
    pending = 0
    if queue is not None:
        pending = len(queue.pending())
        for row in queue.audit_log():
            action = str(row["action"])
            if action in _VERDICT_ACTIONS:
                verdicts[action] += 1

    return AdoptionReport(
        runs=len(records),
        findings=sum(len(record.findings) for record in records),
        review_required=sum(len(record.review_required()) for record in records),
        review_pending=pending,
        cost_usd=round(sum(record.usage.cost_usd for record in records), 6),
        simulated_runs=sum(1 for record in records if record.usage.simulated),
        workflows=dict(sorted(workflows.items())),
        verdicts=dict(sorted(verdicts.items())),
        by_day=dict(sorted(by_day.items())),
    )
