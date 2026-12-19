"""Metric bricks. Each metric returns None when it is not applicable.

None means "cannot be measured on this sample", never zero: a run with no
golden issues has no recall, and pretending it scored 0.0 would poison the
scorecard history.
"""

from __future__ import annotations

from typing import Protocol

from fde_kit.evals.golden import EvalSample, match_findings
from fde_kit.kernel.registry import Registry


class Metric(Protocol):
    name: str

    def compute(self, sample: EvalSample) -> float | None: ...


class Recall:
    name = "recall"

    def compute(self, sample: EvalSample) -> float | None:
        total = len(sample.golden.issues)
        if not total:
            return None
        matched = len(match_findings(sample.findings, sample.golden).pairs)
        return round(matched / total, 4)


class Precision:
    name = "precision"

    def compute(self, sample: EvalSample) -> float | None:
        total = len(sample.findings)
        if not total:
            return None
        matched = len(match_findings(sample.findings, sample.golden).pairs)
        return round(matched / total, 4)


class CitationGrounding:
    name = "citation_grounding"

    def compute(self, sample: EvalSample) -> float | None:
        if sample.grounding is None:
            return None
        return sample.grounding.validity


class F1:
    name = "f1"

    def compute(self, sample: EvalSample) -> float | None:
        precision = Precision().compute(sample)
        recall = Recall().compute(sample)
        if precision is None or recall is None:
            return None
        if precision + recall == 0:
            return 0.0
        return round(2 * precision * recall / (precision + recall), 4)


METRICS: Registry[Metric] = Registry("metric")
for _metric in (Recall(), Precision(), CitationGrounding(), F1()):
    METRICS.register(_metric.name, _metric)


def compute_metrics(sample: EvalSample, names: list[str]) -> dict[str, float | None]:
    return {name: METRICS.get(name).compute(sample) for name in names}
