"""Data contracts shared by every FDE Kit brick.

The kernel is deliberately small: documents go in, findings with citations come
out, and usage and gate decisions travel with them. Domain bricks extend the
``metadata`` envelopes rather than changing these envelopes, so one console,
one scorecard and one HITL queue can serve every engagement.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


class AccessLevel(StrEnum):
    """Document sensitivity, ordered from least to most restricted."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"

    @property
    def rank(self) -> int:
        return _ACCESS_RANK[self]


_ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.PUBLIC: 0,
    AccessLevel.INTERNAL: 1,
    AccessLevel.CONFIDENTIAL: 2,
    AccessLevel.RESTRICTED: 3,
}


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingSource(StrEnum):
    """Where a finding came from: the model or a deterministic rule."""

    MODEL = "model"
    RULE = "rule"


class GateReason(StrEnum):
    """Why the HITL gate routed a finding to a human."""

    MISSING_CITATION = "missing_citation"
    UNGROUNDED_CITATION = "ungrounded_citation"
    MISSING_CONFIDENCE = "missing_confidence"
    LOW_CONFIDENCE = "low_confidence"
    MISSING_IMPACT = "missing_impact"
    HIGH_IMPACT = "high_impact"
    RULE_ERROR = "rule_error"
    CONFLICT = "conflict"


class Document(BaseModel):
    """One source document in an engagement corpus."""

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    text: str
    access: AccessLevel = AccessLevel.INTERNAL
    source: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class CitationRole(StrEnum):
    """What a citation is doing for its finding.

    Only SUPPORTING and CONTRADICTING are load-bearing; CONTEXT is background
    and never causes a downgrade on its own.
    """

    SUPPORTING = "supporting"
    CONTRADICTING = "contradicting"
    CONTEXT = "context"


class Citation(BaseModel):
    """A verbatim quote attributed to one document.

    ``doc_id`` is one of the unit ids the context packet exposed to the model
    (``DOC-001``) or the corpus id of the document (``policy_security``).
    """

    doc_id: str
    quote: str
    section: str | None = None
    role: CitationRole = CitationRole.SUPPORTING


class Finding(BaseModel):
    """One issue found by a model or a rule, with its evidence."""

    id: str
    title: str
    summary: str = ""
    severity: Severity = Severity.MEDIUM
    confidence: float | None = None
    citations: list[Citation] = Field(default_factory=list)
    source: FindingSource = FindingSource.MODEL
    rule_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("confidence")
    @classmethod
    def _clamp_confidence(cls, value: float | None) -> float | None:
        if value is None:
            return None
        return min(max(value, 0.0), 1.0)


class Usage(BaseModel):
    """Token, latency and cost accounting for one model call."""

    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    simulated: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cache_hit_rate(self) -> float:
        if not self.input_tokens:
            return 0.0
        return round(self.cached_tokens / self.input_tokens, 4)


class Completion(BaseModel):
    """The model's raw text answer plus its usage."""

    text: str
    usage: Usage = Field(default_factory=Usage)


class BuiltContext(BaseModel):
    """A fully assembled request, ready to send.

    ``units`` maps every id the model may cite to its exact text, which is what
    the grounding verifier checks quotes against.
    """

    messages: list[dict[str, str]]
    units: dict[str, str]
    tokens: int = 0
    stable_prefix_tokens: int = 0
    section_tokens: dict[str, int] = Field(default_factory=dict)


class GateDecision(BaseModel):
    """Why a finding may or may not be auto-cleared."""

    required: bool
    reasons: list[GateReason] = Field(default_factory=list)
    detail: str = ""


class GroundingIssue(BaseModel):
    """One citation that failed verification."""

    finding_id: str
    doc_id: str
    reason: str


class TraceEvent(BaseModel):
    """One timed step of a run, rendered by the console's trace view."""

    step: str
    duration_ms: float = 0.0
    detail: str = ""
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class GroundingReport(BaseModel):
    """Aggregate result of checking every citation against the packet units."""

    citations: int = 0
    valid: int = 0
    no_citation_findings: int = 0
    issues: list[GroundingIssue] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def validity(self) -> float:
        if not self.citations:
            return 0.0
        return round(self.valid / self.citations, 4)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def hallucinated_citation_rate(self) -> float:
        if not self.citations:
            return 0.0
        return round(len(self.issues) / self.citations, 4)

    def issues_for(self, finding_id: str) -> list[GroundingIssue]:
        return [issue for issue in self.issues if issue.finding_id == finding_id]


class RunRecord(BaseModel):
    """Everything one audit run produced, serializable as the run artifact."""

    engagement: str
    run_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    request: str = ""
    findings: list[Finding] = Field(default_factory=list)
    gates: dict[str, GateDecision] = Field(default_factory=dict)
    grounding: GroundingReport = Field(default_factory=GroundingReport)
    usage: Usage = Field(default_factory=Usage)
    rule_errors: list[str] = Field(default_factory=list)
    trace: list[TraceEvent] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def review_required(self) -> list[Finding]:
        return [f for f in self.findings if f.id in self.gates and self.gates[f.id].required]
