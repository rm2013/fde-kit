"""Scorecard: the one-page, board-readable result of an eval run."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Scorecard(BaseModel):
    engagement: str
    metrics: dict[str, float | None] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            f"# Scorecard - {self.engagement}",
            "",
            "| Metric | Value |",
            "| --- | --- |",
        ]
        for name, value in self.metrics.items():
            lines.append(f"| {name} | {'n/a' if value is None else f'{value:.3f}'} |")
        if self.notes:
            lines.extend(["", "## Notes", ""])
            lines.extend(f"- {note}" for note in self.notes)
        return "\n".join(lines)

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)
