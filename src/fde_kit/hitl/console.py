"""Workflow adapters: how a domain workflow plugs into the console.

Each adapter is a small translation layer between one workflow and the
console's normalized view:

* ``seed_cases`` provides demo findings,
* ``run`` executes the workflow and returns a kernel run record,
* ``resolve`` applies a human verdict to a review item.

Adding a workflow means writing one adapter and registering it. The server and
the UI need no changes - the same rule the enterprise HITL console proved.
"""

from __future__ import annotations

from typing import Protocol

from fde_kit.app import Application
from fde_kit.hitl.queue import ReviewItem, ReviewQueue, Verdict
from fde_kit.kernel.models import Finding, RunRecord


class WorkflowAdapter(Protocol):
    name: str

    def seed_cases(self) -> list[Finding]: ...

    def run(self, request: str | None = None) -> RunRecord: ...

    def resolve(
        self, finding_id: str, verdict: Verdict, *, reviewer: str, note: str = ""
    ) -> ReviewItem: ...


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, WorkflowAdapter] = {}

    def register(self, adapter: WorkflowAdapter) -> WorkflowAdapter:
        if adapter.name in self._adapters:
            raise ValueError(f"workflow {adapter.name!r} is already registered")
        self._adapters[adapter.name] = adapter
        return adapter

    def get(self, name: str) -> WorkflowAdapter:
        try:
            return self._adapters[name]
        except KeyError:
            available = ", ".join(self.names()) or "none"
            raise KeyError(f"unknown workflow {name!r}; available: {available}") from None

    def names(self) -> list[str]:
        return sorted(self._adapters)


class EngagementAdapter:
    """One FDE Kit Application as a console workflow.

    Findings that the gate routes to review are submitted to the queue. The
    queue is keyed by finding id, so the same issue is reviewed once across
    runs rather than every time it reappears.
    """

    def __init__(self, application: Application, queue: ReviewQueue) -> None:
        self.application = application
        self.queue = queue
        self.name = "engagement"
        self.engagement = application.manifest.name

    def seed_cases(self) -> list[Finding]:
        return [item.finding for item in self.queue.pending()]

    def run(self, request: str | None = None) -> RunRecord:
        record = self.application.audit(request).record
        for finding in record.findings:
            decision = record.gates.get(finding.id)
            if decision is None or not decision.required:
                continue
            if finding.id in {item.finding.id for item in self.queue.pending()}:
                continue
            try:
                self.queue.submit(finding, decision)
            except ValueError:
                # A terminal verdict already exists for this finding id.
                continue
        return record

    def resolve(
        self, finding_id: str, verdict: Verdict, *, reviewer: str, note: str = ""
    ) -> ReviewItem:
        return self.queue.decide(finding_id, verdict, reviewer=reviewer, note=note)


def default_adapters(application: Application, queue: ReviewQueue) -> AdapterRegistry:
    registry = AdapterRegistry()
    registry.register(EngagementAdapter(application, queue))
    return registry
