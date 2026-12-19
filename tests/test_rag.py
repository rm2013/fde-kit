from __future__ import annotations

import pytest

from fde_kit.context.packet import FullContextPacketBuilder
from fde_kit.context.rag import RagPacketBuilder, TfidfIndex, chunk_documents, tokenize
from fde_kit.kernel.models import Document

DOCS = [
    Document(
        id="policy",
        title="Policy",
        text=(
            "# Policy\n\n"
            "Privileged access is reviewed every 90 days by the system owner.\n\n"
            "Parking permits are issued by facilities on request.\n"
        ),
    ),
    Document(
        id="vendor",
        title="Vendor",
        text=(
            "# Vendor\n\n"
            "Vendor parking permits are issued annually.\n\n"
            "Privileged vendor accounts are reviewed every 180 days.\n"
        ),
    ),
]


def test_tokenize_drops_stopwords() -> None:
    assert tokenize("The vendor is Reviewed every 180 days") == [
        "vendor",
        "reviewed",
        "every",
        "180",
        "days",
    ]


def test_chunking_covers_every_paragraph() -> None:
    chunks = chunk_documents(DOCS, chunk_chars=120, overlap_chars=20)
    assert chunks
    joined = "\n".join(chunk.text for chunk in chunks)
    for phrase in ("90 days", "Parking permits", "180 days", "Vendor parking"):
        assert phrase in joined
    assert all(chunk.doc_id in {"policy", "vendor"} for chunk in chunks)
    assert chunks[0].label.startswith("policy#C")


def test_chunk_parameters_are_validated() -> None:
    with pytest.raises(ValueError, match="chunk_chars"):
        chunk_documents(DOCS, chunk_chars=0)
    with pytest.raises(ValueError, match="overlap_chars"):
        chunk_documents(DOCS, chunk_chars=100, overlap_chars=100)


def test_tfidf_ranks_the_relevant_chunk_first() -> None:
    chunks = chunk_documents(DOCS, chunk_chars=120, overlap_chars=0)
    hits = TfidfIndex(chunks).search("privileged access review", top_k=3)
    assert hits
    assert "privileged" in hits[0][1].text.lower()
    assert len(hits) <= 3
    with pytest.raises(ValueError, match="top_k"):
        TfidfIndex(chunks).search("anything", top_k=0)


def test_rag_packet_is_smaller_but_grounds_against_full_documents() -> None:
    full = FullContextPacketBuilder(system_prompt="sys").build(DOCS, "privileged access review")
    rag = RagPacketBuilder(system_prompt="sys", top_k=2, chunk_chars=120, overlap_chars=0).build(
        DOCS, "privileged access review"
    )

    assert rag.tokens < full.tokens
    assert "<excerpt" in rag.messages[1]["content"]
    assert rag.messages[1]["content"].rstrip().endswith("</request>")
    assert rag.units["policy"] == DOCS[0].text
    assert rag.units["vendor"] == DOCS[1].text
    assert rag.stable_prefix_tokens == rag.section_tokens["system"]
    assert rag.section_tokens["excerpts"] > 0


def test_rag_request_first_order() -> None:
    rag = RagPacketBuilder(system_prompt="sys", top_k=1, chunk_chars=120, overlap_chars=0)
    context = rag.build(DOCS, "parking", order="request_first")
    assert context.messages[1]["content"].startswith("<request>")
