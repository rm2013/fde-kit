from __future__ import annotations

import pytest

from fde_kit.kernel.models import AccessLevel, Finding, GateDecision, Usage
from fde_kit.kernel.plugins import instantiate, load_ref
from fde_kit.kernel.registry import Registry
from fde_kit.kernel.tokens import estimate_messages, estimate_tokens


def test_registry_roundtrip() -> None:
    registry: Registry[str] = Registry("thing")
    registry.register("b", "second")
    registry.register("a", "first")
    assert registry.names() == ["a", "b"]
    assert registry.get("a") == "first"
    assert "b" in registry
    with pytest.raises(KeyError, match="unknown thing"):
        registry.get("missing")


def test_registry_rejects_conflicting_duplicate() -> None:
    registry: Registry[str] = Registry("thing")
    registry.register("a", "first")
    registry.register("a", "first")
    with pytest.raises(ValueError, match="already registered"):
        registry.register("a", "other")


def test_plugin_instantiation_with_options() -> None:
    rule = instantiate(
        "fde_kit.rules.builtin:ForbiddenPatternRule", {"pattern": "secret", "severity": "low"}
    )
    assert rule.pattern == "secret"
    assert load_ref("fde_kit.rules.builtin:ForbiddenPatternRule") is type(rule)


def test_plugin_ref_validation() -> None:
    with pytest.raises(ValueError, match="package.module:Name"):
        load_ref("fde_kit.rules.builtin")
    with pytest.raises(AttributeError, match="no attribute"):
        load_ref("fde_kit.rules.builtin:DoesNotExist")
    with pytest.raises(ValueError, match="cannot take options"):
        instantiate("fde_kit.kernel.tokens:estimate_tokens", {"text": "x"})


def test_token_estimation_is_approximate_and_never_zero_for_text() -> None:
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 400) == 100
    assert estimate_messages([{"role": "user", "content": "a" * 8}]) == 2


def test_access_levels_are_ordered() -> None:
    assert AccessLevel.PUBLIC.rank < AccessLevel.INTERNAL.rank
    assert AccessLevel.INTERNAL.rank < AccessLevel.CONFIDENTIAL.rank
    assert AccessLevel.CONFIDENTIAL.rank < AccessLevel.RESTRICTED.rank


def test_usage_computes_totals_and_cache_hit_rate() -> None:
    usage = Usage(input_tokens=1000, cached_tokens=800, output_tokens=50)
    assert usage.total_tokens == 1050
    assert usage.cache_hit_rate == 0.8


def test_gate_decision_serializes() -> None:
    finding = Finding(id="F-1", title="x")
    decision = GateDecision(required=True, reasons=[], detail="")
    payload = decision.model_dump()
    assert payload["required"] is True
    assert finding.confidence is None
