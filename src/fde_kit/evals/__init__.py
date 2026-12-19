"""Eval bricks: golden sets, metrics and scorecards."""

from fde_kit.evals.golden import EvalSample, GoldenIssue, GoldenSet, MatchResult, match_findings
from fde_kit.evals.metrics import METRICS, Metric, compute_metrics
from fde_kit.evals.scorecard import Scorecard

__all__ = [
    "METRICS",
    "EvalSample",
    "GoldenIssue",
    "GoldenSet",
    "MatchResult",
    "Metric",
    "Scorecard",
    "compute_metrics",
    "match_findings",
]
