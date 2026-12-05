from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable

from adperf.contract.types import EventsPayload, JobChanged, LedgerChanged

Event = JobChanged | LedgerChanged

RING = 1000
LONGEST_WAIT = 30.0


class EventLog:
    def __init__(self) -> None:
        self._events: deque[Event] = deque(maxlen=RING)
        self._last = 0
        self._closed = False
        self._cond = threading.Condition()

    def publish(self, make: Callable[[int], Event]) -> None:
        with self._cond:
            self._last += 1
            self._events.append(make(self._last))
            self._cond.notify_all()

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def since(self, after: int, wait: float) -> EventsPayload:
        deadline = min(wait, LONGEST_WAIT) if wait > 0 else 0.0
        with self._cond:
            self._cond.wait_for(lambda: self._last > after or self._closed, timeout=deadline)
            return EventsPayload(
                cursor=self._last, events=[e for e in self._events if e.id > after]
            )
