from __future__ import annotations

from importlib import import_module

import pytest

from adperf import engine
from adperf.ledger import connect_ledger
from tests.synthetic import day, ingest_day

_ledger = import_module("adperf.engine._ledger")
DAYS = 14
LATE = 3.0


def _history(path, *, extra: float = 0.0):
    con = connect_ledger(path)
    for d in range(DAYS):
        ingest_day(con, d)
        engine.run(con, as_of=day(d))
    ingest_day(con, DAYS)
    if extra:
        ingest_day(con, DAYS, extra_conversions_per_cell=extra)
    return con


def _answers(report: engine.RunReport) -> list[tuple]:
    return sorted((e.estimate_key, e.value.point, e.value.lo, e.value.hi) for e in report.estimates)


@pytest.mark.parametrize("hook", ["totals", "cells", "cut_stats", "restatements"])
def test_an_upload_committed_mid_run_is_not_half_seen(settings, tmp_path, monkeypatch, hook):
    before = _history(tmp_path / "before.duckdb")
    after = _history(tmp_path / "after.duckdb", extra=LATE)
    racing = _history(tmp_path / "racing.duckdb")
    try:
        clean = {}
        for name, con in (("before", before), ("after", after)):
            report = engine.run(con, as_of=day(DAYS))
            clean[name] = (report.snapshot_id, _answers(report))
        assert clean["before"][1] and clean["before"][1] != clean["after"][1]

        original = getattr(_ledger.Snapshot, hook)
        fired: list[int] = []

        def committing(self, *args, **kwargs):
            if not fired:
                fired.append(1)
                writer = racing.cursor()
                try:
                    ingest_day(writer, DAYS, extra_conversions_per_cell=LATE)
                finally:
                    writer.close()
            return original(self, *args, **kwargs)

        monkeypatch.setattr(_ledger.Snapshot, hook, committing)
        report = engine.run(racing, as_of=day(DAYS))
        assert fired
        assert (report.snapshot_id, _answers(report)) in clean.values()
    finally:
        for con in (before, after, racing):
            con.close()


def test_a_failure_while_the_run_starts_leaves_the_connection_usable(
    settings, tmp_path, monkeypatch
):
    con = _history(tmp_path / "ledger.duckdb")
    try:
        original = _ledger.ledger_mark
        calls: list[int] = []

        def failing(cursor):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("boom")
            return original(cursor)

        monkeypatch.setattr(_ledger, "ledger_mark", failing)
        with pytest.raises(RuntimeError, match="boom"):
            engine.run(con, as_of=day(DAYS))
        monkeypatch.setattr(_ledger, "ledger_mark", original)
        assert engine.run(con, as_of=day(DAYS)).estimates
    finally:
        con.close()


def test_a_ledger_that_never_settles_stops_after_a_few_attempts(settings, tmp_path, monkeypatch):
    con = _history(tmp_path / "ledger.duckdb")
    try:
        original = _ledger.ledger_mark
        counter = iter(range(10**6))
        monkeypatch.setattr(_ledger, "ledger_mark", lambda cursor: next(counter))
        with pytest.raises(RuntimeError, match="kept changing"):
            engine.run(con, as_of=day(DAYS))
        monkeypatch.setattr(_ledger, "ledger_mark", original)
        assert engine.run(con, as_of=day(DAYS)).estimates
    finally:
        con.close()
