"""Grounding bricks: normalized span verification and the per-role policy."""

from fde_kit.grounding.normalize import normalize
from fde_kit.grounding.policy import (
    FindingAssessment,
    FindingGroundingStatus,
    GroundingPolicy,
    PolicyAssessment,
)
from fde_kit.grounding.verifier import (
    CitationCheck,
    CitationVerifier,
    check_citation,
    normalized_units,
)

__all__ = [
    "CitationCheck",
    "CitationVerifier",
    "FindingAssessment",
    "FindingGroundingStatus",
    "GroundingPolicy",
    "PolicyAssessment",
    "check_citation",
    "normalize",
    "normalized_units",
]
