"""The FDE practice kit: discovery, context inventory, engagement plan, field notes.

Templates are packaged with the code so a new engagement starts with the
delivery method already in place, not just the runtime.
"""

from __future__ import annotations

from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from string import Template

_HERE = "fde_kit.delivery"


def _templates() -> Traversable:
    return resources.files(_HERE).joinpath("templates")


def template_names() -> list[str]:
    root = _templates()
    return sorted(item.name for item in root.iterdir() if item.name.endswith(".md"))


def render_template(name: str, **values: str) -> str:
    if not name.endswith(".md"):
        name = f"{name}.md"
    text = _templates().joinpath(name).read_text(encoding="utf-8")
    return Template(text).safe_substitute(values)


def scaffold(target: str | Path, *, engagement: str, force: bool = False) -> list[Path]:
    """Write the delivery kit into ``target/docs``; existing files are kept."""
    docs = Path(target) / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in template_names():
        destination = docs / name
        if destination.exists() and not force:
            continue
        destination.write_text(
            render_template(name, engagement=engagement), encoding="utf-8"
        )
        written.append(destination)
    return written
