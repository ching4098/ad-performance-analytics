from __future__ import annotations

import math
import os
import re
from statistics import NormalDist

import pandas as pd
from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.warehouse import connect
from tests.conftest import FIXTURES
from tests.synthetic import CellScale, day, ingest_day

C1_MOBILE_FALLS_TO_60_PERCENT = CellScale("c1", "mobile", 21, 0.6)


def _ingest(con, days, step=C1_MOBILE_FALLS_TO_60_PERCENT) -> None:
    for d in days:
        ingest_day(con, d, step=step)


def _by_campaign(report: engine.ChangeReport) -> dict[str, engine.Change]:
    return {c.estimate.finding.subject.entity.key: c for c in report.campaigns}


def test_a_shift_is_called_real_and_traced_to_its_segment_and_steady_ones_are_not(con):
    _ingest(con, range(28))
    report = engine.changes(con, as_of=day(27))
    calls = {k: c.call for k, c in _by_campaign(report).items()}
    assert calls == {"c1": "shift", "c2": "steady", "c3": "steady", "c4": "steady"}
    c1 = _by_campaign(report)["c1"]
    assert c1.estimate.value.point < 0.85 * next(
        float(s.values["prev"])
        for s in c1.estimate.finding.evidence.steps
        if s.code == "change.total"
    )
    assert "A real shift" in c1.headline
    assert any("came mostly from device mobile" in p for p in c1.path)
    assert report.drivers and report.drivers[0][0] == "C1"
    assert report.campaigns[0] is c1, "real shifts are listed first"


def test_a_young_week_is_read_once_late_conversions_arrive_not_as_a_drop(con):
    _ingest(con, range(21), step=None)
    report = engine.changes(con, as_of=day(20))
    for change in report.campaigns:
        steps = {s.code: s.values for s in change.estimate.finding.evidence.steps}
        total = steps["change.total"]
        assert float(total["seen"]) < 0.85 * float(total["prev"]), (
            "the young week's seen-so-far count should still lack its late conversions"
        )
        assert change.call == "steady", f"seen-so-far read as a drop: {change.headline}"
    assert report.still_to_arrive > 0
    assert "still to arrive" in report.summary[1]


def test_without_a_learned_delay_a_young_window_is_too_early(con):
    _ingest(con, range(7), step=None)
    report = engine.changes(con, as_of=day(6), since=day(4))
    assert report.campaigns
    assert {c.call for c in report.campaigns} == {"too_early"}
    assert "Too early to tell" in report.campaigns[0].headline


def test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(con):
    _ingest(con, range(35))
    for d in range(14, 21):
        engine.changes(con, as_of=day(d))
    again = engine.changes(con, as_of=day(20))
    assert engine.run(con, as_of=day(20), analyses=(engine.ChangeDetection(),)).newly_logged == 0
    rows = [r for r in engine.track_record(con, as_of=day(34)) if r.analysis.name == "change"]
    assert rows and {r.stratum for r in rows} <= {"shift", "steady", "too_early"}
    assert all("before" in r.median_ape_baselines for r in rows)
    text = engine.explain(con, again.campaigns[0].estimate.estimate_id).text
    assert "Conversions by day 7 after delivery" in text and "normal variation" in text


def test_changes_cli_golden(settings):
    con = connect(settings=settings)
    _ingest(con, range(28))
    con.close()
    runner = CliRunner()
    week = runner.invoke(app, ["changes"])
    since = runner.invoke(app, ["changes", "--since", day(24).isoformat(), "--show", "1"])
    assert week.exit_code == 0 and since.exit_code == 0, week.output + since.output
    text = re.sub(r"^  [0-9a-f]{8}  ", "  <id>  ", week.output + "\n" + since.output, flags=re.M)
    golden = FIXTURES / "golden_changes.txt"
    if os.environ.get("ADPERF_REGOLD"):
        golden.write_text(text, encoding="utf-8")
    assert text == golden.read_text(encoding="utf-8")


Z80 = NormalDist().inv_cdf(0.9)
C1_MOBILE_DOUBLES_FROM_DAY_7 = CellScale("c1", "mobile", 7, 2.0)
C1_MOBILE_TEN_TIMES_ON_DAY_20 = CellScale("c1", "mobile", 20, 10.0)


def _next_window_forecast_by_campaign(con, d: int) -> dict[str, engine.Interval]:
    report = engine.run(con, as_of=day(d), analyses=(engine.ChangeDetection(),))
    return {
        e.finding.subject.entity.key: e.finding.value for e in report.estimates if e.is_prediction
    }


def _log_reach_above_point(v: engine.Interval) -> float:
    return math.log((v.hi + 0.5) / (v.point + 0.5))


def test_the_next_window_range_holds_the_poisson_noise_of_both_windows(con):
    _ingest(con, range(21), step=None)
    forecasts = _next_window_forecast_by_campaign(con, 20)
    assert len(forecasts) == 4
    poisson_windows = 2
    for v in forecasts.values():
        assert (
            _log_reach_above_point(v) >= Z80 * math.sqrt(poisson_windows / (v.point + 0.5)) - 1e-9
        ), "the range must hold the Poisson noise of this window and the next, not one"


def test_a_move_before_two_matured_windows_widens_next_window_ranges(con, tmp_path):
    _ingest(con, range(15), step=None)
    steady = _next_window_forecast_by_campaign(con, 14)["c3"]
    other = connect(tmp_path / "moved.duckdb")
    try:
        _ingest(other, range(15), step=C1_MOBILE_DOUBLES_FROM_DAY_7)
        moved = _next_window_forecast_by_campaign(other, 14)["c3"]
    finally:
        other.close()
    assert abs(moved.point / steady.point - 1) < 0.01, "c3's own count barely moves"
    assert _log_reach_above_point(moved) > 1.5 * _log_reach_above_point(steady), (
        "a move seen only in young days must widen other campaigns' next-window ranges"
    )


def test_a_one_day_spike_in_one_campaign_does_not_widen_every_range(con):
    for d in range(35):
        ingest_day(con, d, step=None, spike=C1_MOBILE_TEN_TIMES_ON_DAY_20)
    assert _log_reach_above_point(_next_window_forecast_by_campaign(con, 34)["c3"]) < 0.2, (
        "the few windows holding c1's spike must not set c3's range"
    )


def test_a_large_steady_campaign_is_not_given_small_campaigns_swings(con):
    level = {
        "big1": lambda t: 1000.0,
        "big2": lambda t: 1000.0,
        "small1": lambda t: 30.0 if (t // 7) % 2 else 15.0,
        "small2": lambda t: 15.0 if (t // 7) % 2 else 30.0,
    }
    for d in range(35):
        rows = [
            {
                "date": day(t),
                "campaign_id": c,
                "campaign_name": c.upper(),
                "clicks": 20.0 * f(t),
                "conversions": f(t),
            }
            for t in range(max(0, d - 7), d + 1)
            for c, f in level.items()
        ]
        engine.ingest_rows(
            con,
            pd.DataFrame(rows),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"levels_{d}.csv",
        )
    forecasts = _next_window_forecast_by_campaign(con, 34)
    assert _log_reach_above_point(forecasts["small1"]) > 0.3, (
        "a small campaign's weekly swings widen its range"
    )
    assert _log_reach_above_point(forecasts["big1"]) < 0.05, (
        "a large steady campaign's range stays near its Poisson noise, not the small swings"
    )
