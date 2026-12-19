"""Deterministic rule bricks: pure checks that never call a model."""

from fde_kit.rules.builtin import CrossDocumentNumberRule, ForbiddenPatternRule
from fde_kit.rules.engine import RuleEngine, RuleRun
from fde_kit.rules.money import as_money, percent

__all__ = [
    "CrossDocumentNumberRule",
    "ForbiddenPatternRule",
    "RuleEngine",
    "RuleRun",
    "as_money",
    "percent",
]
