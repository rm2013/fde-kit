"""Deterministic citation verification.

Every quote must exist in the document it names before any downstream consumer
trusts it. A failed citation is reported, never repaired: the finding keeps its
text and the HITL gate decides what to do with it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from fde_kit.grounding.normalize import normalize
from fde_kit.kernel.models import Finding, GroundingIssue, GroundingReport


class CitationVerifier:
    def __init__(self, *, require_citation: bool = True) -> None:
        self.require_citation = require_citation

    def verify(
        self, findings: Sequence[Finding], units: Mapping[str, str]
    ) -> GroundingReport:
        normalized_units = {unit_id: normalize(text) for unit_id, text in units.items()}
        citations = 0
        valid = 0
        no_citation = 0
        issues: list[GroundingIssue] = []

        for finding in findings:
            if not finding.citations:
                no_citation += 1
                continue
            for citation in finding.citations:
                citations += 1
                source = normalized_units.get(citation.doc_id)
                if source is None:
                    issues.append(
                        GroundingIssue(
                            finding_id=finding.id,
                            doc_id=citation.doc_id,
                            reason="document id not in context",
                        )
                    )
                    continue
                quote = normalize(citation.quote)
                if not quote:
                    issues.append(
                        GroundingIssue(
                            finding_id=finding.id,
                            doc_id=citation.doc_id,
                            reason="empty quote",
                        )
                    )
                elif quote in source:
                    valid += 1
                else:
                    issues.append(
                        GroundingIssue(
                            finding_id=finding.id,
                            doc_id=citation.doc_id,
                            reason="quote not found in document",
                        )
                    )

        return GroundingReport(
            citations=citations,
            valid=valid,
            no_citation_findings=no_citation,
            issues=issues,
        )
