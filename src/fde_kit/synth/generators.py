"""Seeded corpus generators.

Two shapes cover most demos: a small corpus with a planted cross-document
divergence, and a large filler corpus for context-budget and packet-size tests.
"""

from __future__ import annotations

import random

from fde_kit.kernel.models import AccessLevel, Document
from fde_kit.kernel.tokens import estimate_tokens

_FILLER = [
    "The program owner reviews the control annually and records the result in the register.",
    "Exceptions are tracked to closure with an owner, a due date and a linked ticket.",
    "Access is granted by role, approved by the data owner, and removed at offboarding.",
    "Evidence is stored in the controlled repository and referenced by the control id.",
    "The vendor reports material incidents within the contractual notification window.",
]


def retention_corpus(
    *, years: int = 7, conflicting_years: int = 3, seed: int = 7
) -> list[Document]:
    """Three documents with a planted retention divergence and an auto-approval line."""
    rng = random.Random(seed)

    def filler(count: int) -> str:
        return "\n".join(rng.choice(_FILLER) for _ in range(count))

    return [
        Document(
            id="policy_security",
            title="Information Security Policy",
            text=(
                "# Information Security Policy\n\n"
                "## Records management\n\n"
                f"Audit evidence and security records are retained for {years} years "
                "after the end of the fiscal year.\n\n"
                f"{filler(3)}\n"
            ),
            access=AccessLevel.INTERNAL,
        ),
        Document(
            id="vendor_addendum",
            title="Vendor Addendum",
            text=(
                "# Vendor Addendum\n\n"
                "## Article 4 - Data handling\n\n"
                f"Vendor audit logs are retained for {conflicting_years} years.\n\n"
                "Vendor access requests are auto-approved by the account owner.\n\n"
                f"{filler(3)}\n"
            ),
            access=AccessLevel.CONFIDENTIAL,
        ),
        Document(
            id="board_minutes",
            title="Board Minutes",
            text=(
                "# Board Minutes\n\n"
                "The Board approved the vendor addendum without recorded discussion of the "
                "retention change.\n\n"
                f"{filler(2)}\n"
            ),
            access=AccessLevel.RESTRICTED,
        ),
    ]


def scale_corpus(target_tokens: int, *, seed: int = 11, docs: int = 4) -> list[Document]:
    """Filler documents of roughly ``target_tokens`` in total."""
    if target_tokens <= 0 or docs <= 0:
        raise ValueError("target_tokens and docs must be positive")
    rng = random.Random(seed)
    per_doc = max(target_tokens // docs, 1)
    documents: list[Document] = []
    index = 0
    while sum(estimate_tokens(doc.text) for doc in documents) < target_tokens:
        index += 1
        lines = ["# Synthetic Document " + str(index), ""]
        while estimate_tokens("\n".join(lines)) < per_doc:
            lines.append(rng.choice(_FILLER))
        documents.append(
            Document(
                id=f"synthetic_{index:03d}",
                title=f"Synthetic Document {index}",
                text="\n".join(lines),
            )
        )
    return documents
