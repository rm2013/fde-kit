"""Synthetic data bricks: deterministic corpora for demos and tests.

Everything here is seeded and repeatable. Generated documents are clearly
synthetic and must never be presented as customer data.
"""

from fde_kit.synth.generators import retention_corpus, scale_corpus

__all__ = ["retention_corpus", "scale_corpus"]
