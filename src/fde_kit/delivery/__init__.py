"""Delivery bricks: the FDE practice kit and run exporters."""

from fde_kit.delivery.adoption import AdoptionReport, build_adoption_report
from fde_kit.delivery.exports import EXPORTERS, JsonExporter, MarkdownExporter
from fde_kit.delivery.kit import render_template, scaffold, template_names

__all__ = [
    "EXPORTERS",
    "AdoptionReport",
    "JsonExporter",
    "MarkdownExporter",
    "build_adoption_report",
    "render_template",
    "scaffold",
    "template_names",
]
