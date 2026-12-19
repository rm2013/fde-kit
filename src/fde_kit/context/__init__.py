"""Context bricks: corpus ingestion, RBAC, packet assembly, budgets, contracts."""

from fde_kit.context.budget import ContextBudget
from fde_kit.context.contract import JsonFindingsContract, OutputContractError, extract_json_object
from fde_kit.context.ingest import DirectoryCorpus
from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.context.prompts import DEFAULT_AUDIT_SYSTEM_PROMPT
from fde_kit.context.rag import Chunk, RagPacketBuilder, TfidfIndex, chunk_documents, tokenize
from fde_kit.context.rbac import filter_by_access, strictest_access

__all__ = [
    "DEFAULT_AUDIT_SYSTEM_PROMPT",
    "Chunk",
    "ContextBudget",
    "DirectoryCorpus",
    "FullContextPacketBuilder",
    "JsonFindingsContract",
    "OutputContractError",
    "RagPacketBuilder",
    "TfidfIndex",
    "chunk_documents",
    "extract_json_object",
    "filter_by_access",
    "strictest_access",
    "tokenize",
]
