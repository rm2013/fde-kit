"""Application assembler: manifest in, wired pipeline out.

This is the only place that knows how bricks combine. Everything else is a
brick behind a protocol, so an engagement changes the wiring by changing its
manifest, never the kernel.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from fde_kit.context.contract import JsonFindingsContract
from fde_kit.context.ingest import DirectoryCorpus
from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.context.prompts import DEFAULT_AUDIT_SYSTEM_PROMPT
from fde_kit.context.rag import RagPacketBuilder
from fde_kit.context.rbac import filter_by_access
from fde_kit.delivery.exports import EXPORTERS
from fde_kit.evals.golden import EvalSample, GoldenSet
from fde_kit.evals.metrics import METRICS, Metric, compute_metrics
from fde_kit.evals.scorecard import Scorecard
from fde_kit.gateway.offline import ScriptedClient
from fde_kit.gateway.openai_compat import OpenAICompatibleClient
from fde_kit.gateway.pricing import Pricing
from fde_kit.gateway.savant import savant_client
from fde_kit.grounding.policy import GroundingPolicy, PolicyAssessment
from fde_kit.grounding.verifier import CitationVerifier
from fde_kit.hitl.gate import ReviewGate
from fde_kit.kernel.contracts import (
    CorpusSource,
    Exporter,
    Gate,
    Grounder,
    ModelClient,
    OutputContract,
    PacketBuilder,
)
from fde_kit.kernel.manifest import Manifest, load_manifest
from fde_kit.kernel.models import (
    AccessLevel,
    BuiltContext,
    Completion,
    GateDecision,
    GateReason,
    GroundingReport,
    RunRecord,
)
from fde_kit.kernel.plugins import instantiate
from fde_kit.kernel.trace import TraceRecorder
from fde_kit.rules.engine import RuleEngine


@dataclass(frozen=True)
class RunResult:
    record: RunRecord
    context: BuiltContext
    completion: Completion


@dataclass(frozen=True)
class Application:
    manifest: Manifest
    corpus: CorpusSource
    packet_builder: PacketBuilder
    client: ModelClient
    contract: OutputContract
    rules: RuleEngine
    grounder: Grounder
    grounding_policy: GroundingPolicy | None
    gate: Gate
    metrics: dict[str, Metric]
    exporters: dict[str, Exporter]

    def audit(
        self,
        request: str | None = None,
        *,
        max_access: AccessLevel | None = None,
        order: str | None = None,
    ) -> RunResult:
        trace = TraceRecorder()
        documents = self.corpus.load()
        trace.mark("corpus", f"{len(documents)} document(s)")
        if max_access is not None:
            documents = filter_by_access(documents, max_access)
        if not documents:
            raise ValueError(f"no documents are visible at access level {max_access}")
        if max_access is not None:
            trace.mark("rbac", f"{len(documents)} visible at {max_access.value}")

        resolved_order = order or self.manifest.packet.order
        resolved_request = request or self.manifest.request
        context = self.packet_builder.build(
            documents, resolved_request, order=resolved_order
        )
        trace.mark(
            "packet",
            f"{context.tokens} tokens, prefix {context.stable_prefix_tokens}, "
            f"order {resolved_order}",
        )
        completion = self.client.complete(
            context.messages, max_tokens=self.manifest.model.max_tokens
        )
        trace.mark(
            "model",
            f"{completion.usage.total_tokens} tokens, {completion.usage.latency_ms} ms",
        )

        model_findings = self.contract.parse(completion.text)
        trace.mark("contract", f"{len(model_findings)} finding(s)")
        rule_run = self.rules.run(documents, model_findings)
        trace.mark(
            "rules", f"{len(rule_run.findings)} finding(s), {len(rule_run.errors)} error(s)"
        )
        findings = [*model_findings, *rule_run.findings]
        grounding = self.grounder.verify(findings, context.units)
        trace.mark("grounding", f"{grounding.valid}/{grounding.citations} citation(s) valid")

        gate_grounding = grounding
        policy_assessment: PolicyAssessment | None = None
        if self.grounding_policy is not None:
            policy_assessment = self.grounding_policy.assess(findings, context.units)
            downgraded = policy_assessment.downgraded_ids
            gate_grounding = grounding.model_copy(
                update={
                    "issues": [
                        issue for issue in grounding.issues if issue.finding_id in downgraded
                    ]
                }
            )

        gates: dict[str, GateDecision] = {}
        for finding in findings:
            decision = self.gate.route(finding, grounding=gate_grounding)
            if not rule_run.ok:
                reasons = list(decision.reasons)
                if GateReason.RULE_ERROR not in reasons:
                    reasons.append(GateReason.RULE_ERROR)
                decision = GateDecision(
                    required=True,
                    reasons=reasons,
                    detail=", ".join(reason.value for reason in reasons),
                )
            gates[finding.id] = decision
        trace.mark(
            "gate", f"{sum(1 for decision in gates.values() if decision.required)} need review"
        )

        record = RunRecord(
            engagement=self.manifest.name,
            request=resolved_request,
            findings=findings,
            gates=gates,
            grounding=grounding,
            usage=completion.usage,
            rule_errors=rule_run.errors,
            trace=trace.events,
            metadata={
                "domain": self.manifest.domain,
                "model": self.manifest.model.model or self.manifest.model.provider,
                "order": resolved_order,
                "stable_prefix_tokens": context.stable_prefix_tokens,
                "grounding_policy": (
                    policy_assessment.model_dump(mode="json")
                    if policy_assessment is not None
                    else None
                ),
            },
        )
        return RunResult(record=record, context=context, completion=completion)

    def score(self, result: RunResult) -> Scorecard | None:
        return self.score_record(result.record)

    def score_record(self, record: RunRecord) -> Scorecard | None:
        if self.manifest.evals is None:
            return None
        golden = GoldenSet.load(self.manifest.evals.golden)

        findings = record.findings
        grounding = record.grounding
        if self.manifest.evals.sources:
            allowed = set(self.manifest.evals.sources)
            findings = [finding for finding in findings if finding.source in allowed]
            kept = {finding.id for finding in findings}
            issues = [issue for issue in grounding.issues if issue.finding_id in kept]
            citations = sum(len(finding.citations) for finding in findings)
            grounding = GroundingReport(
                citations=citations,
                valid=citations - len(issues),
                no_citation_findings=sum(1 for finding in findings if not finding.citations),
                issues=issues,
            )

        sample = EvalSample(
            case_id=golden.case_id,
            findings=findings,
            golden=golden,
            grounding=grounding,
            usage=record.usage,
        )
        notes: list[str] = []
        if record.usage.simulated:
            notes.append("Offline/scripted run: metrics are plumbing checks, not model evidence.")
        if record.rule_errors:
            notes.append(f"{len(record.rule_errors)} rule error(s): findings are gated.")
        return Scorecard(
            engagement=self.manifest.name,
            metrics=compute_metrics(sample, self.manifest.evals.metrics),
            notes=notes,
        )

    def export(self, result: RunResult, fmt: str) -> str:
        try:
            exporter = self.exporters[fmt]
        except KeyError:
            available = ", ".join(sorted(self.exporters)) or "none"
            raise KeyError(f"unknown export format {fmt!r}; available: {available}") from None
        return exporter.render(result.record)


def _build_corpus(manifest: Manifest) -> CorpusSource:
    if manifest.corpus.source != "directory":
        raise ValueError(
            f"unknown corpus source {manifest.corpus.source!r}; available: directory"
        )
    return DirectoryCorpus(
        manifest.corpus.path,
        default_access=manifest.corpus.default_access,
        access_map=manifest.corpus.access_map,
    )


def _system_prompt(manifest: Manifest) -> str:
    if manifest.prompt.template is not None:
        return manifest.prompt.template.read_text(encoding="utf-8")
    if manifest.prompt.system:
        return manifest.prompt.system
    return DEFAULT_AUDIT_SYSTEM_PROMPT


def _build_packet_builder(manifest: Manifest) -> PacketBuilder:
    spec = manifest.packet
    system_prompt = _system_prompt(manifest)
    if spec.strategy == "full":
        return FullContextPacketBuilder(
            system_prompt=system_prompt,
            id_prefix=spec.id_prefix,
            include_access=spec.include_access,
        )
    if spec.strategy == "rag":
        return RagPacketBuilder(
            system_prompt=system_prompt,
            top_k=spec.rag.top_k,
            chunk_chars=spec.rag.chunk_chars,
            overlap_chars=spec.rag.overlap_chars,
        )
    raise ValueError(
        f"unknown packet strategy {spec.strategy!r}; available: full, rag"
    )


def build_client(manifest: Manifest) -> ModelClient:
    spec = manifest.model
    pricing = Pricing(
        input_per_million=spec.pricing.input_per_million,
        cached_input_per_million=spec.pricing.cached_input_per_million,
        output_per_million=spec.pricing.output_per_million,
    )
    if spec.provider == "offline":
        if spec.fixture is None:
            raise ValueError("offline model requires 'model.fixture' with recorded responses")
        return ScriptedClient.from_file(spec.fixture)
    if spec.provider == "savant":
        return savant_client(
            model=spec.model,
            base_url=spec.base_url,
            api_key=os.getenv(spec.api_key_env) or None,
            pricing=pricing,
            temperature=spec.temperature,
            timeout=spec.timeout_seconds,
            max_retries=spec.max_retries,
        )
    if spec.provider == "openai":
        return OpenAICompatibleClient(
            model=spec.model or "gpt-4o-mini",
            base_url=spec.base_url,
            api_key=os.getenv(spec.api_key_env) or None,
            pricing=pricing,
            temperature=spec.temperature,
            timeout=spec.timeout_seconds,
            max_retries=spec.max_retries,
        )
    raise ValueError(
        f"unknown model provider {spec.provider!r}; available: offline, savant, openai"
    )


def build_app(manifest: Manifest | str | Path) -> Application:
    if not isinstance(manifest, Manifest):
        manifest = load_manifest(manifest)

    metrics: dict[str, Metric] = {}
    if manifest.evals is not None:
        metrics = {name: METRICS.get(name) for name in manifest.evals.metrics}

    policy_name = manifest.gate.grounding_policy
    if policy_name not in {"any", "per_role"}:
        raise ValueError(
            f"unknown grounding policy {policy_name!r}; available: any, per_role"
        )

    return Application(
        manifest=manifest,
        corpus=_build_corpus(manifest),
        packet_builder=_build_packet_builder(manifest),
        client=build_client(manifest),
        contract=JsonFindingsContract(
            strict=manifest.contract.strict,
            max_findings=manifest.contract.max_findings,
        ),
        rules=RuleEngine([instantiate(spec.ref, spec.options) for spec in manifest.rules]),
        grounder=CitationVerifier(),
        grounding_policy=GroundingPolicy() if policy_name == "per_role" else None,
        gate=ReviewGate(
            confidence_below=manifest.gate.confidence_below,
            impact_at_least=manifest.gate.impact_at_least,
            impact_field=manifest.gate.impact_field,
            require_citations=manifest.gate.require_citations,
        ),
        metrics=metrics,
        exporters={name: EXPORTERS.get(name) for name in manifest.exports.formats},
    )
