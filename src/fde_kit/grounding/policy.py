"""Per-role grounding policy.

Blanket downgrading on any bad quote hides model unreliability inside the
abstention bucket and throws away valid restraint. This policy downgrades a
finding only when a failed citation removes the evidence the finding depends
on:

* a finding with contradicting citations must have one verified contradicting
  span (it is claiming a conflict);
* otherwise a finding with supporting citations must have one verified
  supporting span;
* context-only citations are never load-bearing.

A fabricated non-load-bearing quote is still reported (flag + rate), but it does
not by itself send a well-evidenced finding to review.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import StrEnum

from pydantic import BaseModel, Field

from fde_kit.grounding.verifier import check_citation, normalized_units
from fde_kit.kernel.models import (
    CitationRole,
    Finding,
    GroundingIssue,
    GroundingReport,
)


class FindingGroundingStatus(StrEnum):
    VERIFIED = "verified"
    PARTIAL = "partial"
    UNGROUNDED = "ungrounded"
    NO_CITATIONS = "no_citations"
    CONTEXT_ONLY = "context_only"


class FindingAssessment(BaseModel):
    finding_id: str
    status: FindingGroundingStatus
    required_role: CitationRole | None = None
    verified: int = 0
    unverified: int = 0
    downgraded: bool = False
    reason: str = ""
    hallucinated_span_rate: float = 0.0


class PolicyAssessment(BaseModel):
    report: GroundingReport
    findings: list[FindingAssessment] = Field(default_factory=list)

    @property
    def downgraded_ids(self) -> set[str]:
        return {item.finding_id for item in self.findings if item.downgraded}

    def for_finding(self, finding_id: str) -> FindingAssessment | None:
        return next(
            (item for item in self.findings if item.finding_id == finding_id), None
        )


class GroundingPolicy:
    def assess(self, findings: Sequence[Finding], units: Mapping[str, str]) -> PolicyAssessment:
        normalized = normalized_units(units)
        issues: list[GroundingIssue] = []
        assessments: list[FindingAssessment] = []
        citations = 0
        valid = 0
        no_citation = 0

        for finding in findings:
            if not finding.citations:
                no_citation += 1
                assessments.append(
                    FindingAssessment(
                        finding_id=finding.id,
                        status=FindingGroundingStatus.NO_CITATIONS,
                        reason="the finding has no citations",
                    )
                )
                continue

            checks = [check_citation(citation, normalized) for citation in finding.citations]
            citations += len(checks)
            verified = sum(1 for check in checks if check.ok)
            valid += verified
            for check in checks:
                if not check.ok:
                    issues.append(
                        GroundingIssue(
                            finding_id=finding.id,
                            doc_id=check.doc_id,
                            reason=check.reason,
                        )
                    )

            roles = {citation.role for citation in finding.citations}
            if CitationRole.CONTRADICTING in roles:
                required_role: CitationRole | None = CitationRole.CONTRADICTING
            elif CitationRole.SUPPORTING in roles:
                required_role = CitationRole.SUPPORTING
            else:
                required_role = None

            unverified = len(checks) - verified
            rate = round(unverified / len(checks), 4)

            if required_role is None:
                assessments.append(
                    FindingAssessment(
                        finding_id=finding.id,
                        status=FindingGroundingStatus.CONTEXT_ONLY,
                        verified=verified,
                        unverified=unverified,
                        reason="only context citations; nothing to downgrade",
                        hallucinated_span_rate=rate,
                    )
                )
                continue

            load_bearing_ok = any(
                check.ok and citation.role is required_role
                for citation, check in zip(finding.citations, checks, strict=True)
            )
            if load_bearing_ok:
                status = (
                    FindingGroundingStatus.VERIFIED
                    if unverified == 0
                    else FindingGroundingStatus.PARTIAL
                )
                assessments.append(
                    FindingAssessment(
                        finding_id=finding.id,
                        status=status,
                        required_role=required_role,
                        verified=verified,
                        unverified=unverified,
                        reason="load-bearing evidence verified",
                        hallucinated_span_rate=rate,
                    )
                )
            else:
                assessments.append(
                    FindingAssessment(
                        finding_id=finding.id,
                        status=FindingGroundingStatus.UNGROUNDED,
                        required_role=required_role,
                        verified=verified,
                        unverified=unverified,
                        downgraded=True,
                        reason=f"no verified {required_role.value} span",
                        hallucinated_span_rate=rate,
                    )
                )

        report = GroundingReport(
            citations=citations,
            valid=valid,
            no_citation_findings=no_citation,
            issues=issues,
        )
        return PolicyAssessment(report=report, findings=assessments)
