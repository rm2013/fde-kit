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

from dataclasses import replace
from typing import Protocol

from fde_kit.app import Application, build_client
from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.context.rag import RagPacketBuilder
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


def enqueue_gated(record: RunRecord, queue: ReviewQueue) -> None:
    """Submit every finding the gate routed to review, once per finding id."""
    pending = {item.finding.id for item in queue.pending()}
    for finding in record.findings:
        decision = record.gates.get(finding.id)
        if decision is None or not decision.required or finding.id in pending:
            continue
        try:
            queue.submit(finding, decision)
        except ValueError:
            # A terminal verdict already exists for this finding id.
            continue
        pending.add(finding.id)


class EngagementAdapter:
    """One FDE Kit Application as a console workflow.

    The queue is keyed by finding id, so the same issue is reviewed once across
    runs rather than every time it reappears.
    """

    def __init__(self, application: Application, queue: ReviewQueue) -> None:
        self.application = application
        self.queue = queue
        self.name = "engagement"
        self.engagement = application.manifest.name

    def _fresh(self) -> Application:
        """A per-run copy: stateful clients (offline scripts) must not leak."""
        return replace(self.application, client=build_client(self.application.manifest))

    def seed_cases(self) -> list[Finding]:
        return [item.finding for item in self.queue.pending()]

    def run(self, request: str | None = None) -> RunRecord:
        record = self._fresh().audit(request).record
        record.metadata["workflow"] = self.name
        enqueue_gated(record, self.queue)
        return record

    def resolve(
        self, finding_id: str, verdict: Verdict, *, reviewer: str, note: str = ""
    ) -> ReviewItem:
        return self.queue.decide(finding_id, verdict, reviewer=reviewer, note=note)


class RagBaselineAdapter:
    """The A/B control: same engagement and model, retrieval-only context."""

    def __init__(self, application: Application, queue: ReviewQueue) -> None:
        builder = application.packet_builder
        if not isinstance(builder, FullContextPacketBuilder):
            raise TypeError("the RAG baseline adapter needs a full-context engagement")
        self.application = application
        self.queue = queue
        self.name = "rag-baseline"
        self.engagement = application.manifest.name
        self._system_prompt = builder.system_prompt

    def _retrieval_app(self) -> Application:
        spec = self.application.manifest.packet.rag
        builder = RagPacketBuilder(
            system_prompt=self._system_prompt,
            top_k=spec.top_k,
            chunk_chars=spec.chunk_chars,
            overlap_chars=spec.overlap_chars,
        )
        return replace(
            self.application,
            packet_builder=builder,
            client=build_client(self.application.manifest),
        )

    def seed_cases(self) -> list[Finding]:
        return [item.finding for item in self.queue.pending()]

    def run(self, request: str | None = None) -> RunRecord:
        record = self._retrieval_app().audit(request).record
        record.metadata["workflow"] = self.name
        enqueue_gated(record, self.queue)
        return record

    def resolve(
        self, finding_id: str, verdict: Verdict, *, reviewer: str, note: str = ""
    ) -> ReviewItem:
        return self.queue.decide(finding_id, verdict, reviewer=reviewer, note=note)


def default_adapters(application: Application, queue: ReviewQueue) -> AdapterRegistry:
    registry = AdapterRegistry()
    registry.register(EngagementAdapter(application, queue))
    if isinstance(application.packet_builder, FullContextPacketBuilder):
        registry.register(RagBaselineAdapter(application, queue))
    return registry
