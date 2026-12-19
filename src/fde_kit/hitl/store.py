"""Single-node JSON persistence for runs and review state.

Atomic writes (temp file + ``os.replace``) and a POSIX advisory lock. A
database is an engagement decision, not a kernel one: this store is enough for
a console on one machine, and the interfaces are small enough to swap later.

A corrupt file is quarantined, never deleted, and the failure is logged.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
from pathlib import Path
from types import TracebackType
from typing import IO, Any

from fde_kit.hitl.queue import ReviewQueue
from fde_kit.kernel.models import RunRecord

try:  # POSIX advisory locking; elsewhere, atomic writes still protect readers.
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX platforms
    fcntl = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

_RUN_ID = re.compile(r"^[A-Za-z0-9_-]+$")


class FileLock:
    """Exclusive advisory lock around a file, released on exit."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle: IO[str] | None = None

    def __enter__(self) -> FileLock:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self.path.open("a+")
        if fcntl is not None:
            fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._handle is None:
            return
        if fcntl is not None:
            fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        self._handle.close()
        self._handle = None


class JsonStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = FileLock(self.path.with_suffix(self.path.suffix + ".lock"))

    def read(self, default: Any = None) -> Any:
        if not self.path.is_file():
            return default
        with self._lock:
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                corrupt = self.path.with_suffix(
                    f"{self.path.suffix}.corrupt-{time.time_ns()}"
                )
                os.replace(self.path, corrupt)
                logger.warning("quarantined corrupt JSON %s -> %s", self.path, corrupt)
                return default

    def write(self, value: Any) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            descriptor, temporary = tempfile.mkstemp(
                dir=self.path.parent, prefix=f"{self.path.name}.", suffix=".tmp"
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    json.dump(value, handle, indent=2)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, self.path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)


class RunStore:
    """One JSON file per run, named by run id."""

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)

    def _path(self, run_id: str) -> Path:
        if not _RUN_ID.match(run_id):
            raise ValueError(f"invalid run id: {run_id!r}")
        return self.directory / f"{run_id}.json"

    def save(self, record: RunRecord) -> Path:
        path = self._path(record.run_id)
        JsonStore(path).write(record.model_dump(mode="json"))
        return path

    def load(self, run_id: str) -> RunRecord:
        payload = JsonStore(self._path(run_id)).read(None)
        if payload is None:
            raise KeyError(f"run {run_id!r} not found")
        return RunRecord.model_validate(payload)

    def list(self) -> list[RunRecord]:
        if not self.directory.is_dir():
            return []
        records: list[RunRecord] = []
        for path in sorted(self.directory.glob("*.json")):
            payload = JsonStore(path).read(None)
            if payload is None:
                continue
            try:
                records.append(RunRecord.model_validate(payload))
            except ValueError:
                corrupt = path.with_suffix(f"{path.suffix}.corrupt-{time.time_ns()}")
                os.replace(path, corrupt)
                logger.warning("quarantined invalid run record %s -> %s", path, corrupt)
        return sorted(records, key=lambda record: record.created_at, reverse=True)


class ReviewStore:
    """The review queue as one JSON file."""

    def __init__(self, path: str | Path) -> None:
        self._store = JsonStore(path)

    def load(self) -> ReviewQueue:
        payload = self._store.read(None)
        if not payload:
            return ReviewQueue()
        return ReviewQueue.from_dict(payload)

    def save(self, queue: ReviewQueue) -> None:
        self._store.write(queue.to_dict())
