from __future__ import annotations

import itertools
import os
import re
import sys

import pytest
from scripts import brief_simulate

from adperf import engine
from tests.conftest import FIXTURES
from tests.synthetic import day, day_exports

GOLDEN = FIXTURES / "golden_brief_simulate.txt"


class FixedClock:
    def __init__(self) -> None:
        self.ticks = itertools.count()

    def perf_counter(self) -> float:
        return next(self.ticks) * 0.5


def _ingest(ledger, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            engine.ingest_rows(
                ledger,
                s.frame.copy(),
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


def test_brief_simulate_prints_the_golden_report(settings, ledger, monkeypatch, capsys):
    _ingest(ledger, range(23))
    for d in range(8, 16):
        engine.run(ledger, as_of=day(d))
    ledger.close()
    monkeypatch.setattr(brief_simulate, "time", FixedClock())
    monkeypatch.setattr(
        sys, "argv", ["brief_simulate", str(settings.ledger), "--max-day", "6", "--limit", "2"]
    )

    brief_simulate.main()

    out = re.sub(r"r-[0-9a-f]+", "r-ID", capsys.readouterr().out).replace("\r\n", "\n")
    if os.environ.get("ADPERF_REGOLD"):
        GOLDEN.write_text(out, encoding="utf-8", newline="\n")
    assert out == GOLDEN.read_text(encoding="utf-8").replace("\r\n", "\n")


def test_brief_simulate_refuses_a_ledger_with_no_estimates(settings, ledger, monkeypatch):
    ledger.close()
    monkeypatch.setattr(sys, "argv", ["brief_simulate", str(settings.ledger), "--max-day", "1"])

    with pytest.raises(SystemExit, match="no rows"):
        brief_simulate.main()
