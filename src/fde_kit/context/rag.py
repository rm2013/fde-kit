"""Chunked-RAG baseline: the honest control for a full-context claim.

Same system prompt, same request, same model - but the model only sees the
top-k chunks retrieved by TF-IDF cosine similarity. It exists to answer one
question with evidence: does loading the whole corpus actually beat retrieval
on cross-document work?

This is a baseline, not a production retriever. No embeddings, no reranker, no
query rewriting - if the baseline wins, the full-context claim is weak.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.kernel.models import BuiltContext, Document
from fde_kit.kernel.tokens import estimate_tokens

_TOKEN = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "with",
        "will",
    }
)


def tokenize(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text.lower()) if token not in STOPWORDS]


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    index: int
    text: str

    @property
    def label(self) -> str:
        return f"{self.doc_id}#C{self.index}"


def chunk_documents(
    documents: Sequence[Document],
    *,
    chunk_chars: int = 1800,
    overlap_chars: int = 200,
) -> list[Chunk]:
    """Split each document on paragraph boundaries with a character budget."""
    if chunk_chars <= 0:
        raise ValueError("chunk_chars must be positive")
    if not 0 <= overlap_chars < chunk_chars:
        raise ValueError("overlap_chars must be within [0, chunk_chars)")

    chunks: list[Chunk] = []
    for doc in documents:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", doc.text) if p.strip()]
        buffer = ""
        index = 0
        for paragraph in paragraphs:
            candidate = f"{buffer}\n\n{paragraph}" if buffer else paragraph
            if len(candidate) <= chunk_chars:
                buffer = candidate
                continue
            if buffer:
                index += 1
                chunks.append(Chunk(doc_id=doc.id, index=index, text=buffer))
                tail = buffer[-overlap_chars:] if overlap_chars else ""
                buffer = f"{tail}\n\n{paragraph}".strip() if tail else paragraph
            else:
                # One paragraph larger than the budget: hard-split it.
                start = 0
                while start < len(paragraph):
                    index += 1
                    piece = paragraph[start : start + chunk_chars]
                    chunks.append(Chunk(doc_id=doc.id, index=index, text=piece))
                    start += chunk_chars - overlap_chars
                buffer = ""
        if buffer:
            index += 1
            chunks.append(Chunk(doc_id=doc.id, index=index, text=buffer))
    return chunks


class TfidfIndex:
    def __init__(self, chunks: Sequence[Chunk]) -> None:
        if not chunks:
            raise ValueError("cannot index an empty chunk list")
        self.chunks = list(chunks)
        self._counts = [Counter(tokenize(chunk.text)) for chunk in self.chunks]
        document_frequency: Counter[str] = Counter()
        for counts in self._counts:
            document_frequency.update(counts.keys())
        total = len(self.chunks)
        self._idf = {
            term: math.log((1 + total) / (1 + frequency)) + 1.0
            for term, frequency in document_frequency.items()
        }
        self._vectors = [self._weigh(counts) for counts in self._counts]

    def _weigh(self, counts: Counter[str]) -> dict[str, float]:
        return {
            term: (1 + math.log(count)) * self._idf.get(term, 0.0)
            for term, count in counts.items()
        }

    @staticmethod
    def _norm(vector: dict[str, float]) -> float:
        return math.sqrt(sum(value * value for value in vector.values())) or 1.0

    def search(self, query: str, top_k: int) -> list[tuple[float, Chunk]]:
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        query_vector = self._weigh(Counter(tokenize(query)))
        query_norm = self._norm(query_vector)
        scored: list[tuple[float, Chunk]] = []
        for chunk, vector in zip(self.chunks, self._vectors, strict=True):
            dot = sum(
                weight * vector.get(term, 0.0) for term, weight in query_vector.items()
            )
            if dot <= 0:
                continue
            scored.append((dot / (query_norm * self._norm(vector)), chunk))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[:top_k]


class RagPacketBuilder:
    """Top-k chunk retrieval wrapped in the same prompt envelope as full context."""

    def __init__(
        self,
        *,
        system_prompt: str,
        top_k: int = 8,
        chunk_chars: int = 1800,
        overlap_chars: int = 200,
    ) -> None:
        self._full = FullContextPacketBuilder(system_prompt=system_prompt)
        self.top_k = top_k
        self.chunk_chars = chunk_chars
        self.overlap_chars = overlap_chars

    def build(
        self,
        documents: Sequence[Document],
        request: str,
        *,
        order: str = "prefix_first",
    ) -> BuiltContext:
        if order not in ("prefix_first", "request_first"):
            raise ValueError(
                f"order must be 'prefix_first' or 'request_first', got {order!r}"
            )
        chunks = chunk_documents(
            documents, chunk_chars=self.chunk_chars, overlap_chars=self.overlap_chars
        )
        hits = TfidfIndex(chunks).search(request, self.top_k)

        excerpts = "\n\n".join(
            f'<excerpt document="{chunk.doc_id}" chunk="{chunk.index}" '
            f'similarity="{score:.3f}">\n{chunk.text}\n</excerpt>'
            for score, chunk in hits
        )
        request_block = f"<request>\n{request.strip()}\n</request>"
        body = (
            f"{excerpts}\n\n{request_block}"
            if order == "prefix_first"
            else f"{request_block}\n\n{excerpts}"
        )

        # Units stay the FULL documents: grounding must judge the quote against
        # the source, not against the retrieved excerpt, or retrieval failure
        # would be misreported as hallucination.
        full = self._full.build(documents, request, order=order)
        section_tokens = {
            "system": estimate_tokens(self._full.system_prompt),
            "excerpts": estimate_tokens(excerpts),
            "request": estimate_tokens(request_block),
        }
        return BuiltContext(
            messages=[
                {"role": "system", "content": self._full.system_prompt},
                {"role": "user", "content": body},
            ],
            units=full.units,
            tokens=sum(section_tokens.values()),
            stable_prefix_tokens=section_tokens["system"],
            section_tokens=section_tokens,
        )
