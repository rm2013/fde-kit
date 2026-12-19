"""Engagement manifests: an app is a manifest plus the bricks it names.

All paths in a manifest are resolved relative to the manifest's own directory,
so an engagement folder is self-contained and can be copied or archived whole.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from fde_kit.kernel.models import AccessLevel, FindingSource


class CorpusSpec(BaseModel):
    source: str = "directory"
    path: Path
    default_access: AccessLevel = AccessLevel.INTERNAL
    access_map: dict[str, AccessLevel] = Field(default_factory=dict)


class ModelSpec(BaseModel):
    provider: str = "offline"
    model: str | None = None
    base_url: str | None = None
    api_key_env: str = "SUBQ_API_KEY"
    fixture: Path | None = None
    pricing: str = "default"
    max_tokens: int = 16000


class PromptSpec(BaseModel):
    template: Path | None = None
    system: str | None = None


class RuleSpec(BaseModel):
    ref: str
    options: dict[str, Any] = Field(default_factory=dict)


class GateSpec(BaseModel):
    confidence_below: float = 0.8
    impact_at_least: Decimal | None = None
    impact_field: str = "impact_usd"
    require_citations: bool = True
    grounding_policy: str = "any"  # any | per_role


class EvalSpec(BaseModel):
    golden: Path
    metrics: list[str] = Field(
        default_factory=lambda: ["recall", "precision", "citation_grounding"]
    )
    sources: list[FindingSource] = Field(default_factory=list)  # empty = every source


class ExportSpec(BaseModel):
    formats: list[str] = Field(default_factory=lambda: ["markdown", "json"])


class Manifest(BaseModel):
    """The declarative description of one FDE application."""

    name: str
    domain: str = "generic"
    description: str = ""
    request: str = "Audit the corpus and report every material issue."
    corpus: CorpusSpec
    model: ModelSpec = Field(default_factory=ModelSpec)
    prompt: PromptSpec = Field(default_factory=PromptSpec)
    rules: list[RuleSpec] = Field(default_factory=list)
    gate: GateSpec = Field(default_factory=GateSpec)
    evals: EvalSpec | None = None
    exports: ExportSpec = Field(default_factory=ExportSpec)
    ui: str = "audit_console"
    metadata: dict[str, Any] = Field(default_factory=dict)


_PATH_FIELDS: tuple[tuple[str, str], ...] = (
    ("corpus", "path"),
    ("model", "fixture"),
    ("prompt", "template"),
    ("evals", "golden"),
)


def _resolve_paths(raw: dict[str, Any], base: Path) -> None:
    for section, key in _PATH_FIELDS:
        node = raw.get(section)
        if not isinstance(node, dict) or not isinstance(node.get(key), str):
            continue
        path = Path(node[key]).expanduser()
        if not path.is_absolute():
            node[key] = str(base / path)


def load_manifest(path: str | Path) -> Manifest:
    manifest_path = Path(path)
    if manifest_path.is_dir():
        manifest_path = manifest_path / "fde.yaml"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest not found: {manifest_path}")
    raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"manifest must be a mapping, got {type(raw).__name__}")
    _resolve_paths(raw, manifest_path.parent)
    return Manifest.model_validate(raw)
