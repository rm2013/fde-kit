"""Full-context packet builder.

No chunking, no vector store: every document goes into one request. Document
blocks form the stable prefix so provider prompt caching can reuse them across
requests for the same corpus; the request goes last (or first, for the
lost-in-the-middle experiment).

Every document gets two unit aliases: its packet marker (``DOC-001``) and its
corpus id (``policy_security``). Citations verify against either.
"""

from __future__ import annotations

from collections.abc import Sequence

from fde_kit.kernel.models import BuiltContext, Document
from fde_kit.kernel.tokens import estimate_tokens

ORDERS = ("prefix_first", "request_first")


class FullContextPacketBuilder:
    def __init__(
        self,
        *,
        system_prompt: str,
        id_prefix: str = "DOC",
        include_access: bool = True,
    ) -> None:
        self.system_prompt = system_prompt
        self.id_prefix = id_prefix
        self.include_access = include_access

    def build(
        self,
        documents: Sequence[Document],
        request: str,
        *,
        order: str = "prefix_first",
    ) -> BuiltContext:
        if order not in ORDERS:
            raise ValueError(f"order must be one of {ORDERS}, got {order!r}")
        if not documents:
            raise ValueError("cannot build a packet from an empty corpus")

        units: dict[str, str] = {}
        blocks: list[str] = []
        # Preserve the caller's order: DirectoryCorpus already sorts by path, and
        # a stable order is what makes the prefix cacheable across requests.
        for index, doc in enumerate(documents, start=1):
            marker = f"{self.id_prefix}-{index:03d}"
            units[marker] = doc.text
            units.setdefault(doc.id, doc.text)
            access = f' access="{doc.access.value}"' if self.include_access else ""
            blocks.append(
                f'<document id="{marker}" corpus_id="{doc.id}" '
                f'title="{doc.title}"{access}>\n'
                f"{doc.text.strip()}\n"
                f"</document>"
            )

        documents_block = "\n\n".join(blocks)
        request_block = f"<request>\n{request.strip()}\n</request>"
        if order == "prefix_first":
            body = f"{documents_block}\n\n{request_block}"
        else:
            body = f"{request_block}\n\n{documents_block}"

        section_tokens = {
            "system": estimate_tokens(self.system_prompt),
            "documents": estimate_tokens(documents_block),
            "request": estimate_tokens(request_block),
        }
        stable_prefix = section_tokens["system"] + section_tokens["documents"]
        if order == "request_first":
            stable_prefix = section_tokens["system"]

        return BuiltContext(
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": body},
            ],
            units=units,
            tokens=sum(section_tokens.values()),
            stable_prefix_tokens=stable_prefix,
            section_tokens=section_tokens,
        )
