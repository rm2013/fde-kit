"""The kernel: shared data contracts, protocols, registries and manifest loading.

Everything in this package is engagement-agnostic. If a type or helper knows
about a vertical (healthcare, GRC, supply chain), it belongs in ``domains/``,
not here.
"""

from fde_kit.kernel.contracts import (
    CorpusSource,
    Exporter,
    Gate,
    Grounder,
    ModelClient,
    OutputContract,
    PacketBuilder,
    Rule,
)
from fde_kit.kernel.manifest import Manifest, load_manifest
from fde_kit.kernel.models import (
    AccessLevel,
    BuiltContext,
    Citation,
    CitationRole,
    Completion,
    Document,
    Finding,
    FindingSource,
    GateDecision,
    GateReason,
    GroundingIssue,
    GroundingReport,
    RunRecord,
    Severity,
    Usage,
)
from fde_kit.kernel.registry import Registry
from fde_kit.kernel.trace import TraceRecorder

__all__ = [
    "AccessLevel",
    "BuiltContext",
    "Citation",
    "CitationRole",
    "Completion",
    "CorpusSource",
    "Document",
    "Exporter",
    "Finding",
    "FindingSource",
    "Gate",
    "GateDecision",
    "GateReason",
    "Grounder",
    "GroundingIssue",
    "GroundingReport",
    "Manifest",
    "ModelClient",
    "OutputContract",
    "PacketBuilder",
    "Registry",
    "Rule",
    "RunRecord",
    "Severity",
    "TraceRecorder",
    "Usage",
    "load_manifest",
]
