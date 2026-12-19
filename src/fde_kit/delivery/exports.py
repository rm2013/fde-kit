"""Run exporters: the artifact that leaves the building."""

from __future__ import annotations

from fde_kit.kernel.contracts import Exporter
from fde_kit.kernel.models import RunRecord
from fde_kit.kernel.registry import Registry


class MarkdownExporter:
    name = "markdown"

    def render(self, record: RunRecord) -> str:
        usage_note = " (simulated)" if record.usage.simulated else ""
        lines = [
            f"# Run {record.run_id} - {record.engagement}",
            "",
            f"- Created: {record.created_at.isoformat()}",
            f"- Findings: {len(record.findings)}",
            f"- Review required: {len(record.review_required())}",
            (
                f"- Citation validity: {record.grounding.validity:.1%} "
                f"({record.grounding.valid}/{record.grounding.citations})"
            ),
            f"- Tokens: {record.usage.total_tokens:,} (cached {record.usage.cached_tokens:,})",
            f"- Cost: ${record.usage.cost_usd:.6f}{usage_note}",
            "",
            "## Findings",
            "",
        ]
        for finding in record.findings:
            decision = record.gates.get(finding.id)
            confidence = "n/a" if finding.confidence is None else f"{finding.confidence:.2f}"
            if decision is not None and decision.required:
                hitl = f"required - {decision.detail}"
            else:
                hitl = "auto-clear eligible"
            source = finding.source.value
            if finding.rule_id:
                source = f"{source} ({finding.rule_id})"
            lines.extend(
                [
                    f"### {finding.id} - {finding.title}",
                    "",
                    f"- Severity: {finding.severity.value}",
                    f"- Source: {source}",
                    f"- Confidence: {confidence}",
                    f"- HITL: {hitl}",
                    "",
                    finding.summary or "_No summary._",
                    "",
                    "Evidence:",
                    "",
                ]
            )
            for citation in finding.citations:
                where = citation.doc_id
                if citation.section:
                    where = f"{where} / {citation.section}"
                lines.extend([f"> {citation.quote}", f"> - {where}", ""])
        if record.rule_errors:
            lines.extend(["## Rule errors", ""])
            lines.extend(f"- {error}" for error in record.rule_errors)
        return "\n".join(lines)


class JsonExporter:
    name = "json"

    def render(self, record: RunRecord) -> str:
        return record.model_dump_json(indent=2)


EXPORTERS: Registry[Exporter] = Registry("exporter")
EXPORTERS.register("markdown", MarkdownExporter())
EXPORTERS.register("json", JsonExporter())
