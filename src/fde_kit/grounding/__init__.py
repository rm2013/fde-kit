"""Grounding bricks: normalized span verification of model citations."""

from fde_kit.grounding.normalize import normalize
from fde_kit.grounding.verifier import CitationVerifier

__all__ = ["CitationVerifier", "normalize"]
