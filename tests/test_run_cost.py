from __future__ import annotations

from importlib import import_module

import pandas as pd
import pytest

from adperf import engine
from tests.synthetic import day, ingest_day

_ledger = import_module("adperf.engine._ledger")
_types = import_module("adperf.engine._types")
DAYS = 14
ANALYSES = (engine.DelayForecast(), engine.CampaignTotal())


@pytest.fixture
def filled(ledger):
    for d in range(DAYS):
        ingest_day(ledger, d)
        engine.run(ledger, as_of=day(d), analyses=ANALYSES)
    ingest_day(ledger, DAYS)
    return ledger


def test_a_run_forecasts_each_scope_once_even_when_two_analyses_need_it(filled, monkeypatch):
    calls: list[tuple[int, object]] = []
    original = engine.DelayForecast.run

    def counted(self, snap, scope):
        calls.append((self.horizon_days, scope))
        return original(self, snap, scope)

    monkeypatch.setattr(engine.DelayForecast, "run", counted)
    report = engine.run(filled, as_of=day(DAYS), analyses=ANALYSES)

    assert any(str(e.analysis).startswith("campaign_total") for e in report.estimates)
    assert any(str(e.analysis).startswith("delay_forecast") for e in report.estimates)
    assert len(calls) == len(set(calls)), "a delay forecast was recomputed for the same scope"


def test_a_run_reads_scores_as_columns_not_objects(filled, monkeypatch):
    built: list[int] = []
    original = _ledger.Score

    def counted(*args, **kwargs):
        built.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(_ledger, "Score", counted)
    report = engine.run(filled, as_of=day(DAYS), analyses=ANALYSES)

    assert report.estimates
    assert not built, "the calibration read one Score object per scored forecast"


def test_a_run_hashes_each_estimate_a_fixed_number_of_times(filled, monkeypatch):
    hashed: list[int] = []
    original = _types._digest

    def counted(*parts):
        hashed.append(1)
        return original(*parts)

    monkeypatch.setattr(_types, "_digest", counted)
    report = engine.run(filled, as_of=day(DAYS), analyses=ANALYSES)

    assert report.estimates
    assert len(hashed) <= 2 * len(report.estimates) + len(report.recommendations), (
        "an estimate key or id was hashed again instead of reused"
    )


def test_a_shorter_restatement_history_is_cut_from_a_longer_one_already_read(filled, monkeypatch):
    snap = _ledger.snapshot(filled, day(DAYS))
    fresh = _ledger.snapshot(filled, day(DAYS))._read_restatements("campaign", 3)
    reads: list[int] = []
    original = _ledger.Snapshot._read_restatements

    def counted(self, level, max_age_days):
        reads.append(max_age_days)
        return original(self, level, max_age_days)

    monkeypatch.setattr(_ledger.Snapshot, "_read_restatements", counted)
    longer = snap.restatements("campaign", max_age_days=30)
    shorter = snap.restatements("campaign", max_age_days=3)

    assert reads == [30]
    assert len(shorter) < len(longer)
    pd.testing.assert_frame_equal(shorter, fresh, check_exact=True)
