"""Access control for corpora and findings.

Two rules, both fail-closed:
* a document is visible only when its access rank is at or below the caller's;
* a finding inherits the STRICTEST access of any document it cites, and an
  unknown cited document counts as restricted.
"""

from __future__ import annotations

from collections.abc import Sequence

from fde_kit.kernel.models import AccessLevel, Citation, Document


def filter_by_access(
    documents: Sequence[Document], max_access: AccessLevel
) -> list[Document]:
    return [doc for doc in documents if doc.access.rank <= max_access.rank]


def strictest_access(
    citations: Sequence[Citation], documents: Sequence[Document]
) -> AccessLevel:
    by_id = {doc.id: doc for doc in documents}
    levels: list[AccessLevel] = []
    for citation in citations:
        doc = by_id.get(citation.doc_id)
        levels.append(doc.access if doc is not None else AccessLevel.RESTRICTED)
    if not levels:
        return AccessLevel.RESTRICTED
    return max(levels, key=lambda level: level.rank)
