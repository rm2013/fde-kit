"""Output contracts: turn model text into kernel findings.

The default contract accepts the JSON shape described in the prompt pack. It
never silently drops output: a malformed finding becomes a zero-confidence,
citation-free finding, which the HITL gate then routes to a human. Strict mode
raises instead, for tests and for engagements that prefer a hard failure.
"""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from fde_kit.kernel.models import Finding, FindingSource, Severity


class OutputContractError(ValueError):
    """The model answer does not satisfy the output contract."""


def extract_json_object(text: str) -> dict[str, Any]:
    """Find the first complete JSON object in text, tolerating fences and prose."""
    cleaned = re.sub(r"^\s*```(?:json)?|```\s*$", "", text.strip(), flags=re.MULTILINE).strip()
    decoder = json.JSONDecoder()
    start = cleaned.find("{")
    while start != -1:
        try:
            value, _ = decoder.raw_decode(cleaned[start:])
        except json.JSONDecodeError:
            start = cleaned.find("{", start + 1)
            continue
        if isinstance(value, dict):
            return value
        start = cleaned.find("{", start + 1)
    raise OutputContractError("no JSON object found in model output")


class JsonFindingsContract:
    def __init__(self, *, strict: bool = False, max_findings: int = 50) -> None:
        self.strict = strict
        self.max_findings = max_findings

    def parse(self, text: str) -> list[Finding]:
        payload = extract_json_object(text)
        raw = payload.get("findings")
        if not isinstance(raw, list):
            raise OutputContractError("JSON object must contain a 'findings' array")

        findings: list[Finding] = []
        for index, item in enumerate(raw[: self.max_findings], start=1):
            if not isinstance(item, dict):
                if self.strict:
                    raise OutputContractError(f"finding #{index} is not an object")
                findings.append(self._malformed(index, item, "finding is not an object"))
                continue
            try:
                findings.append(Finding.model_validate(item))
            except ValidationError as exc:
                if self.strict:
                    raise OutputContractError(f"finding #{index} is invalid: {exc}") from exc
                findings.append(self._malformed(index, item, str(exc)))
        return findings

    @staticmethod
    def _malformed(index: int, raw: Any, error: str) -> Finding:
        return Finding(
            id=f"MALFORMED-{index}",
            title="Malformed finding in model output",
            summary="The output contract could not validate this finding; review the raw payload.",
            severity=Severity.INFO,
            confidence=0.0,
            citations=[],
            source=FindingSource.MODEL,
            metadata={"error": error, "raw": raw if isinstance(raw, dict) else str(raw)},
        )
