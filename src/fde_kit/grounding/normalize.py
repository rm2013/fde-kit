"""Normalize text before comparing a quote with its source.

Unicode NFKC, folded quotes and dashes, collapsed whitespace. Matching is done
on normalized copies; offsets are therefore in normalized coordinates and a
caller that needs raw offsets must re-locate the quote in the original.
"""

from __future__ import annotations

import unicodedata

_FOLD = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u00a0": " ",
}


def normalize(text: str) -> str:
    out = unicodedata.normalize("NFKC", text)
    for source, target in _FOLD.items():
        out = out.replace(source, target)
    return " ".join(out.split())
