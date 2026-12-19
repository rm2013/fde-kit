"""Deterministic citation verification.

Every quote must exist in the document it names before any downstream consumer
trusts it. A failed citation is reported, never repaired: the finding keeps its
text and the HITL gate decides what to do with it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fde_kit.grounding.normalize import normalize
from fde_kit.kernel.models import Citation, Finding, GroundingIssue, GroundingReport


@dataclass(frozen=True)
class CitationCheck:
    doc_id: str
    ok: bool
    reason: str = ""


def normalized_units(units: Mapping[str, str]) -> dict[str, str]:
    return {unit_id: normalize(text) for unit_id, text in units.items()}


def check_citation(citation: Citation, units: Mapping[str, str]) -> CitationCheck:
    """Check one citation against already-normalized units."""
    source = units.get(citation.doc_id)
    if source is None:
        return CitationCheck(citation.doc_id, False, "document id not in context")
    quote = normalize(citation.quote)
    if not quote:
        return CitationCheck(citation.doc_id, False, "empty quote")
    if quote in source:
        return CitationCheck(citation.doc_id, True)
    return CitationCheck(citation.doc_id, False, "quote not found in document")


class CitationVerifier:
    def __init__(self, *, require_citation: bool = True) -> None:
        self.require_citation = require_citation

    def verify(
        self, findings: Sequence[Finding], units: Mapping[str, str]
    ) -> GroundingReport:
        normalized = normalized_units(units)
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
                check = check_citation(citation, normalized)
                if check.ok:
                    valid += 1
                else:
                    issues.append(
                        GroundingIssue(
                            finding_id=finding.id,
                            doc_id=check.doc_id,
                            reason=check.reason,
                        )
                    )

        return GroundingReport(
            citations=citations,
            valid=valid,
            no_citation_findings=no_citation,
            issues=issues,
        )
