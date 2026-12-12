from __future__ import annotations

import logging
import queue
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from adperf.contract.types import (
    Envelope,
    FinishedJob,
    Job,
    JobChanged,
    JobKind,
    JobState,
    LedgerChanged,
    LedgerReason,
    Say,
)
from adperf.ledger_faults import refusal_for

from . import say
from .events import EventLog

if TYPE_CHECKING:
    import duckdb

log = logging.getLogger("adperf.service")

KEPT = 200
RESULT_TTL = 60.0


Reread = Callable[["duckdb.DuckDBPyConnection"], Envelope[Any]]


@dataclass(frozen=True)
class Done:
    value: Any
    say: Say | None = None
    changed: bool = True
    reread: Reread | None = None


class Stopping(RuntimeError):
    pass


Work = Callable[["duckdb.DuckDBPyConnection"], Done]


@dataclass
class JobRecord:
    id: str
    kind: JobKind
    work: Work
    reason: LedgerReason
    key: str | None
    state: JobState = "queued"
    detail: Say | None = None
    value: Any = None
    reread: Reread | None = None
    finished_at: float = 0.0
    error: Exception | None = None
    finished: threading.Event = field(default_factory=threading.Event)

    def wire(self) -> Job:
        return Job(
            id=self.id,
            kind=self.kind,
            state=self.state,
            say=say.job_say(self.kind, self.state, self.detail),
        )

    def outcome(self, con: duckdb.DuckDBPyConnection) -> Job | FinishedJob:
        job, value = self.wire(), self.value
        if self.state == "done" and value is None and self.reread is not None:
            value = self.reread(con)
        if self.state == "done" and isinstance(value, Envelope):
            return FinishedJob(**dict(job), result=value)
        return job


class Jobs:
    def __init__(self, con: duckdb.DuckDBPyConnection, events: EventLog) -> None:
        self._cursor = con.cursor()
        self._events = events
        self._queue: queue.Queue[JobRecord | None] = queue.Queue()
        self._records: OrderedDict[str, JobRecord] = OrderedDict()
        self._lock = threading.Lock()
        self._next = 0
        self._revision = 0
        self._failures: OrderedDict[str, tuple[int, Job]] = OrderedDict()
        self.last_finished = time.monotonic()
        self._stopped = False
        self._thread = threading.Thread(target=self._loop, name="adperf-writer")
        self._thread.start()

    @property
    def revision(self) -> int:
        return self._revision

    def failure(self, key: str) -> Job | None:
        with self._lock:
            found = self._failures.get(key)
        return found[1] if found is not None and found[0] == self._revision else None

    def busy(self) -> bool:
        with self._lock:
            return any(r.state in ("queued", "running") for r in self._records.values())

    def submit(
        self, kind: JobKind, work: Work, *, reason: LedgerReason, key: str | None = None
    ) -> JobRecord:
        with self._lock:
            if key is not None:
                for r in self._records.values():
                    if r.key == key and r.state in ("queued", "running"):
                        return r
            if self._stopped:
                raise Stopping("the service is stopping")
            self._next += 1
            record = JobRecord(f"j{self._next}", kind, work, reason, key)
            self._records[record.id] = record
            while len(self._records) > KEPT:
                oldest = next(
                    (i for i, r in self._records.items() if r.state in ("done", "failed")), None
                )
                if oldest is None:
                    break
                del self._records[oldest]
            self._queue.put(record)
        self._announce(record)
        return record

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._records.get(job_id)

    def listing(self) -> list[Job]:
        with self._lock:
            return [r.wire() for r in self._records.values()]

    def stop(self) -> None:
        with self._lock:
            self._stopped = True
        self._queue.put(None)
        self._thread.join()
        self._cursor.close()

    def _announce(self, record: JobRecord) -> None:
        job = record.wire()
        self._events.publish(lambda n: JobChanged(kind="job_changed", id=n, job=job))

    def _settle(self, record: JobRecord, state: JobState) -> None:
        self.last_finished = record.finished_at = time.monotonic()
        record.state = state
        if record.key is None or record.kind != "recompute":
            return
        with self._lock:
            if state == "failed":
                self._failures[record.key] = (self._revision, record.wire())
                self._failures.move_to_end(record.key)
                while len(self._failures) > KEPT:
                    self._failures.popitem(last=False)
            else:
                self._failures.pop(record.key, None)

    def _expire(self) -> float | None:
        now = time.monotonic()
        wait: float | None = None
        with self._lock:
            for r in self._records.values():
                if r.value is None or r.state != "done":
                    continue
                left = r.finished_at + RESULT_TTL - now
                if left <= 0:
                    r.value = None
                else:
                    wait = left if wait is None else min(wait, left)
        return wait

    def _loop(self) -> None:
        while True:
            try:
                record = self._queue.get(timeout=self._expire())
            except queue.Empty:
                continue
            if record is None:
                return
            self._run(record)

    def _run(self, record: JobRecord) -> None:
        record.state = "running"
        self._announce(record)
        changed = False
        try:
            done = record.work(self._cursor)
            record.value, record.detail, changed = done.value, done.say, done.changed
            record.reread = done.reread
            self._settle(record, "done")
        except Exception as exc:
            log.exception("job %s failed", record.id)
            record.error = refusal_for(exc) or exc
            record.detail = say.failed(str(record.error) or type(exc).__name__)
            self._settle(record, "failed")
        if changed:
            self._revision += 1
        self._announce(record)
        if changed:
            revision, reason = self._revision, record.reason
            self._events.publish(
                lambda n: LedgerChanged(
                    kind="ledger_changed", id=n, revision=revision, reason=reason
                )
            )
        record.finished.set()
