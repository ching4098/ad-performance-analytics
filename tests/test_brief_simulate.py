from __future__ import annotations

import sys

import pytest
from scripts import brief_simulate

from adperf import engine
from tests.synthetic import day, day_exports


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


def test_brief_simulate_runs_end_to_end_on_a_small_ledger(settings, ledger, monkeypatch, capsys):
    _ingest(ledger, range(23))
    for d in range(8, 16):
        engine.run(ledger, as_of=day(d))
    ledger.close()
    monkeypatch.setattr(
        sys, "argv", ["brief_simulate", str(settings.ledger), "--max-day", "6", "--limit", "2"]
    )

    brief_simulate.main()

    out = capsys.readouterr().out
    assert "approved " in out
    assert "brief seconds:" in out
    assert "brief 7 days after the last approval" in out


def test_brief_simulate_refuses_a_ledger_with_no_estimates(settings, ledger, monkeypatch):
    ledger.close()
    monkeypatch.setattr(sys, "argv", ["brief_simulate", str(settings.ledger), "--max-day", "1"])

    with pytest.raises(SystemExit, match="no rows"):
        brief_simulate.main()
