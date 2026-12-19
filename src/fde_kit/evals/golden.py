"""Golden sets: what a correct run should have found, and how predictions map to it.

The matcher is deliberately simple and documented as such: a prediction matches
a golden issue by exact id, or by a keyword in title/summary plus (optionally)
citing one of the required documents. It is a regression gate, not a semantic
judge; an engagement that needs semantic matching plugs in its own comparator.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field

from fde_kit.kernel.models import Finding, GroundingReport, Usage


class GoldenIssue(BaseModel):
    id: str
    title_keywords: list[str] = Field(default_factory=list)
    required_docs: list[str] = Field(default_factory=list)

    def matches(self, finding: Finding) -> bool:
        if finding.id == self.id:
            return True
        if not self.title_keywords and not self.required_docs:
            # An issue with no criteria must not match every finding.
            return False
        haystack = f"{finding.title} {finding.summary}".lower()
        if self.title_keywords and not any(
            keyword.lower() in haystack for keyword in self.title_keywords
        ):
            return False
        if self.required_docs:
            cited = {citation.doc_id for citation in finding.citations}
            if not cited & set(self.required_docs):
                return False
        return True


class GoldenSet(BaseModel):
    case_id: str = "default"
    issues: list[GoldenIssue] = Field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> GoldenSet:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(payload)


class EvalSample(BaseModel):
    case_id: str
    findings: list[Finding] = Field(default_factory=list)
    golden: GoldenSet
    grounding: GroundingReport | None = None
    usage: Usage | None = None


@dataclass(frozen=True)
class MatchResult:
    pairs: list[tuple[str, str]]  # (finding id, golden issue id)
    unmatched_findings: list[str]
    unmatched_issues: list[str]


def match_findings(findings: list[Finding], golden: GoldenSet) -> MatchResult:
    remaining = list(golden.issues)
    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    for finding in findings:
        hit = next((issue for issue in remaining if issue.matches(finding)), None)
        if hit is None:
            unmatched.append(finding.id)
        else:
            pairs.append((finding.id, hit.id))
            remaining.remove(hit)
    return MatchResult(
        pairs=pairs,
        unmatched_findings=unmatched,
        unmatched_issues=[issue.id for issue in remaining],
    )
