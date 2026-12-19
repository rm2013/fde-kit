from __future__ import annotations

from decimal import Decimal

import pytest

from fde_kit.gateway.pricing import Pricing, priced_usage
from fde_kit.kernel.manifest import ModelSpec
from fde_kit.kernel.models import AccessLevel, Finding, GateDecision, Usage
from fde_kit.kernel.plugins import instantiate, load_ref
from fde_kit.kernel.registry import Registry
from fde_kit.kernel.tokens import estimate_messages, estimate_tokens
from fde_kit.kernel.trace import TraceRecorder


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


def test_pricing_is_configuration_and_uses_decimal() -> None:
    pricing = Pricing(Decimal("0.40"), Decimal("0.04"), Decimal("1.20"))
    usage = priced_usage(
        input_tokens=1_000_000,
        cached_tokens=2_000_000,
        output_tokens=1_000_000,
        latency_ms=12.3456,
        pricing=pricing,
    )
    assert usage.cached_tokens == 1_000_000  # clamped to input tokens
    assert usage.cost_usd == pytest.approx(1.24)
    assert usage.latency_ms == 12.35


def test_manifest_pricing_defaults_to_unpriced() -> None:
    spec = ModelSpec()
    assert spec.pricing.input_per_million == Decimal("0")
    assert spec.pricing.cached_input_per_million == Decimal("0")
    assert spec.pricing.output_per_million == Decimal("0")
    assert Pricing().configured is False


def test_manifest_temperature_is_optional() -> None:
    assert ModelSpec().temperature is None
    assert ModelSpec(temperature=0.2).temperature == 0.2


def test_trace_recorder_times_each_step() -> None:
    recorder = TraceRecorder()
    recorder.mark("corpus", "3 documents")
    recorder.mark("model")
    assert [event.step for event in recorder.events] == ["corpus", "model"]
    assert recorder.events[0].detail == "3 documents"
    assert all(event.duration_ms >= 0 for event in recorder.events)
    assert recorder.total_ms == pytest.approx(
        sum(event.duration_ms for event in recorder.events)
    )
