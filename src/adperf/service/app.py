from __future__ import annotations

import logging
import os
import secrets
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date

import duckdb

from adperf import __version__
from adperf.config import Settings
from adperf.contract.types import CONTRACT_VERSION
from adperf.engine import PreparedUpload
from adperf.ledger import Mode, open_ledger
from adperf.ledger_faults import refusal_for

from . import say, state
from .events import EventLog
from .jobs import Jobs
from .routes import Refusal
from .server import ServiceHTTPServer

log = logging.getLogger("adperf.service")

PREPARED_KEPT = 4
DRAIN_SECONDS = 5.0
INTERRUPT_SECONDS = 2.0
INTERRUPT_POLL_SECONDS = 0.05


def _refuse_stopping() -> Refusal:
    return Refusal(503, "stopping", say.STOPPING.text)


class Service:
    def __init__(self, settings: Settings, today: Callable[[], date] = date.today) -> None:
        self.settings = settings
        self.today = today
        self.token = secrets.token_urlsafe(32)
        self.service_id = secrets.token_hex(8)
        self.opened = open_ledger(settings, Mode.write)
        self.ledger = self.opened.con
        self.events = EventLog()
        self.jobs = Jobs(self.ledger, self.events)
        try:
            self._http = ServiceHTTPServer(self)
        except BaseException:
            self.jobs.stop()
            self.opened.close()
            raise
        self.port: int = self._http.server_address[1]
        self.stopped = threading.Event()
        self._cursors = threading.Lock()
        self._open: set[duckdb.DuckDBPyConnection] = set()
        self._prepared: OrderedDict[str, PreparedUpload] = OrderedDict()
        self._busy = 0
        self._last = time.monotonic()
        self._stopping = False
        self._guard = threading.Lock()
        self._drained = threading.Condition(self._guard)
        self._serving: threading.Thread | None = None

    def start(self) -> None:
        try:
            self._serving = threading.Thread(
                target=self._http.serve_forever, kwargs={"poll_interval": 0.1}, name="adperf-http"
            )
            self._serving.start()
            threading.Thread(target=self._watch_idle, name="adperf-idle", daemon=True).start()
            state.write_info(
                self.settings,
                state.ServiceInfo(
                    pid=os.getpid(),
                    port=self.port,
                    token=self.token,
                    service_id=self.service_id,
                    engine=__version__,
                    contract=CONTRACT_VERSION,
                ),
            )
        except BaseException:
            self.stop()
            raise

    def wait(self) -> None:
        while not self.stopped.wait(0.5):
            pass

    @contextmanager
    def reader(self) -> Iterator[duckdb.DuckDBPyConnection]:
        with self._cursors:
            if self._stopping:
                raise _refuse_stopping()
            cursor = self.ledger.cursor()
            self._open.add(cursor)
        try:
            yield cursor
        except duckdb.InterruptException:
            raise _refuse_stopping() from None
        except (OSError, duckdb.Error) as exc:
            fault = refusal_for(exc, self.opened.path)
            if fault is None:
                raise
            raise fault from exc
        finally:
            with self._cursors:
                self._open.discard(cursor)
            cursor.close()

    def keep(self, prepared: PreparedUpload) -> None:
        with self._guard:
            self._prepared[prepared.upload_id] = prepared
            self._prepared.move_to_end(prepared.upload_id)
            while len(self._prepared) > PREPARED_KEPT:
                self._prepared.popitem(last=False)

    def prepared(self, upload_id: str) -> PreparedUpload | None:
        with self._guard:
            return self._prepared.get(upload_id)

    @contextmanager
    def working(self) -> Iterator[None]:
        with self._guard:
            if self._stopping:
                raise _refuse_stopping()
            self._busy += 1
            self._last = time.monotonic()
        try:
            yield
        finally:
            with self._guard:
                self._busy -= 1
                self._last = time.monotonic()
                self._drained.notify_all()

    def stop_soon(self) -> None:
        threading.Thread(target=self.stop, name="adperf-stop").start()

    def stop(self) -> None:
        with self._guard:
            if self._stopping:
                return
            self._stopping = True
        try:
            if self._serving is not None:
                self._http.shutdown()
                self._serving.join()
            self.events.close()
            self._drain_requests()
            self.jobs.stop()
            self._http.server_close()
            self._close_ledger()
        finally:
            try:
                state.remove_info(self.settings, self.service_id)
            finally:
                self.stopped.set()

    def _requests_done(self, wait: float) -> bool:
        with self._guard:
            return self._drained.wait_for(lambda: self._busy == 0, wait)

    def _drain_requests(self) -> None:
        if self._requests_done(DRAIN_SECONDS):
            return
        log.warning("requests still running after %.0f s; interrupting their reads", DRAIN_SECONDS)
        deadline = time.monotonic() + INTERRUPT_SECONDS
        while time.monotonic() < deadline:
            with self._cursors:
                for cursor in self._open:
                    cursor.interrupt()
            if self._requests_done(INTERRUPT_POLL_SECONDS):
                return
        log.warning("requests still running after their reads were interrupted")

    def _close_ledger(self) -> None:
        with self._cursors:
            try:
                self.opened.close()
            except Exception:
                log.exception("the ledger did not close cleanly")

    def _idle_for(self) -> float:
        with self._guard:
            if self._busy or self.jobs.busy():
                return 0.0
            return time.monotonic() - max(self._last, self.jobs.last_finished)

    def _watch_idle(self) -> None:
        limit = self.settings.service_idle_seconds
        while not self.stopped.wait(min(1.0, limit / 4)):
            if self._idle_for() >= limit:
                log.info("idle for %.0f s; stopping", limit)
                self.stop()
                return
