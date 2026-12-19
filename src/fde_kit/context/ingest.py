"""Directory corpus source: one text file per document.

Metadata is derived from the file itself, never guessed: the id is the relative
path without its suffix, the title is the first Markdown heading (or the stem),
and the access level comes from an explicit map or the configured default.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from fde_kit.kernel.models import AccessLevel, Document


def _first_heading(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return None


class DirectoryCorpus:
    SUFFIXES = frozenset({".md", ".markdown", ".txt", ".json"})

    def __init__(
        self,
        path: str | Path,
        *,
        default_access: AccessLevel = AccessLevel.INTERNAL,
        access_map: Mapping[str, AccessLevel] | None = None,
    ) -> None:
        self.path = Path(path)
        self.default_access = default_access
        self.access_map = dict(access_map or {})

    def load(self) -> list[Document]:
        root = self.path
        if not root.is_dir():
            raise NotADirectoryError(f"corpus directory not found: {root}")

        documents: list[Document] = []
        for file in sorted(root.rglob("*")):
            if not file.is_file() or file.suffix.lower() not in self.SUFFIXES:
                continue
            relative = file.relative_to(root).as_posix()
            doc_id = relative.rsplit(".", 1)[0].replace("/", "-")
            text = file.read_text(encoding="utf-8")
            access = self.access_map.get(relative, self.access_map.get(doc_id, self.default_access))
            documents.append(
                Document(
                    id=doc_id,
                    title=_first_heading(text) or file.stem.replace("-", " ").title(),
                    text=text,
                    access=access,
                    source=relative,
                )
            )

        if not documents:
            raise ValueError(f"no documents found in {root} (looked for {sorted(self.SUFFIXES)})")
        return documents
