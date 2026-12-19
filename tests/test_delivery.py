from __future__ import annotations

from pathlib import Path

from fde_kit.delivery.kit import render_template, scaffold, template_names


def test_delivery_kit_has_the_practice_templates() -> None:
    names = template_names()
    assert names == [
        "context_inventory.md",
        "discovery_kit.md",
        "engagement_30_60_90.md",
        "field_notes.md",
    ]


def test_render_template_substitutes_the_engagement() -> None:
    rendered = render_template("discovery_kit", engagement="acme-payer")
    assert "# Discovery kit - acme-payer" in rendered
    assert "$engagement" not in rendered


def test_scaffold_writes_once_and_respects_force(tmp_path: Path) -> None:
    written = scaffold(tmp_path, engagement="acme")
    assert len(written) == 4
    first = (tmp_path / "docs" / "discovery_kit.md").read_text(encoding="utf-8")
    assert "acme" in first

    marker = tmp_path / "docs" / "discovery_kit.md"
    marker.write_text("edited", encoding="utf-8")
    assert scaffold(tmp_path, engagement="acme") == []
    assert marker.read_text(encoding="utf-8") == "edited"

    rewritten = scaffold(tmp_path, engagement="acme", force=True)
    assert len(rewritten) == 4
    assert "acme" in marker.read_text(encoding="utf-8")
