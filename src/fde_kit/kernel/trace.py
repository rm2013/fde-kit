"""Tiny step timer: the trace a run carries for the console and for debugging.

Each mark records the time since the previous mark, so the trace reads as a
timeline of the pipeline rather than a list of absolute timestamps.
"""

from __future__ import annotations

import time

from fde_kit.kernel.models import TraceEvent


class TraceRecorder:
    def __init__(self) -> None:
        self._last = time.perf_counter()
        self.events: list[TraceEvent] = []

    def mark(self, step: str, detail: str = "") -> None:
        now = time.perf_counter()
        self.events.append(
            TraceEvent(step=step, duration_ms=round((now - self._last) * 1000, 2), detail=detail)
        )
        self._last = now

    @property
    def total_ms(self) -> float:
        return round(sum(event.duration_ms for event in self.events), 2)
