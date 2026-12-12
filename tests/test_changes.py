from __future__ import annotations

import math
import os
import re
from datetime import date, timedelta
from statistics import NormalDist

import pandas as pd
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.config import get_settings
from adperf.ledger import Mode, open_ledger
from tests.conftest import FIXTURES, explain_text
from tests.synthetic import CellScale, day, ingest_day, ingest_seasonal_history

C1_MOBILE_FALLS_TO_60_PERCENT = CellScale("c1", "mobile", 21, 0.6)


def _ingest(ledger, days, step=C1_MOBILE_FALLS_TO_60_PERCENT) -> None:
    for d in days:
        ingest_day(ledger, d, step=step)


def _by_campaign(report: engine.ChangeReport) -> dict[str, engine.Change]:
    return {c.estimate.finding.subject.entity.key: c for c in report.campaigns}


def test_a_shift_is_called_real_and_traced_to_its_segment_and_steady_ones_are_not(ledger):
    _ingest(ledger, range(28))
    report = engine.changes(ledger, as_of=day(27))
    calls = {k: c.call for k, c in _by_campaign(report).items()}
    assert calls == {"c1": "shift", "c2": "steady", "c3": "steady", "c4": "steady"}
    c1 = _by_campaign(report)["c1"]
    assert c1.estimate.value.point < 0.85 * next(
        float(s.values["prev"])
        for s in c1.estimate.finding.evidence.steps
        if s.code == "change.total"
    )
    shown = {c.subject.key: c for c in engine.changes_view(report).data.campaigns}["c1"]
    assert "A real shift" in shown.headline.text
    assert any("came mostly from device mobile" in p.text for p in shown.path)
    assert report.drivers and report.drivers[0][0] == "C1"
    assert report.campaigns[0] is c1, "real shifts are listed first"


def test_a_young_week_is_read_once_late_conversions_arrive_not_as_a_drop(ledger):
    _ingest(ledger, range(21), step=None)
    report = engine.changes(ledger, as_of=day(20))
    for change in report.campaigns:
        steps = {s.code: s.values for s in change.estimate.finding.evidence.steps}
        total = steps["change.total"]
        assert float(total["seen"]) < 0.85 * float(total["prev"]), (
            "the young week's seen-so-far count should still lack its late conversions"
        )
        assert change.call == "steady", f"seen-so-far read as a drop: {change.estimate}"
    assert report.still_to_arrive > 0
    assert "still to arrive" in engine.changes_view(report).data.summary[1].text


def test_without_a_learned_delay_a_young_window_is_too_early(ledger):
    _ingest(ledger, range(7), step=None)
    report = engine.changes(ledger, as_of=day(6), since=day(4))
    assert report.campaigns
    assert {c.call for c in report.campaigns} == {"too_early"}
    assert "Too early to tell" in engine.changes_view(report).data.campaigns[0].headline.text


def test_a_call_is_logged_with_a_next_window_forecast_that_gets_scored(ledger):
    _ingest(ledger, range(35))
    for d in range(14, 21):
        engine.changes(ledger, as_of=day(d))
    again = engine.changes(ledger, as_of=day(20))
    assert engine.run(ledger, as_of=day(20), analyses=(engine.ChangeDetection(),)).newly_logged == 0
    rows = [r for r in engine.track_record(ledger, as_of=day(34)) if r.analysis.name == "change"]
    assert rows and {r.stratum for r in rows} <= {"shift", "steady", "too_early"}
    assert all("before" in r.median_ape_baselines for r in rows)
    text = explain_text(ledger, again.campaigns[0].estimate.estimate_id)
    assert "Conversions by day 7 after delivery" in text and "normal variation" in text


def test_changes_script_golden(settings):
    ledger = open_ledger(settings, Mode.read).con
    _ingest(ledger, range(28))
    ledger.close()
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


def _next_window_forecast_by_campaign(ledger, d: int) -> dict[str, engine.Interval]:
    report = engine.run(ledger, as_of=day(d), analyses=(engine.ChangeDetection(),))
    return {
        e.finding.subject.entity.key: e.finding.value for e in report.estimates if e.is_prediction
    }


def _log_reach_above_point(v: engine.Interval) -> float:
    return math.log((v.hi + 0.5) / (v.point + 0.5))


def test_the_next_window_range_holds_the_poisson_noise_of_both_windows(ledger):
    _ingest(ledger, range(21), step=None)
    forecasts = _next_window_forecast_by_campaign(ledger, 20)
    assert len(forecasts) == 4
    poisson_windows = 2
    for v in forecasts.values():
        assert (
            _log_reach_above_point(v) >= Z80 * math.sqrt(poisson_windows / (v.point + 0.5)) - 1e-9
        ), "the range must hold the Poisson noise of this window and the next, not one"


def test_a_move_before_two_matured_windows_widens_next_window_ranges(ledger, tmp_path):
    _ingest(ledger, range(15), step=None)
    steady = _next_window_forecast_by_campaign(ledger, 14)["c3"]
    other = open_ledger(get_settings(), Mode.read, path=tmp_path / "moved.duckdb").con
    try:
        _ingest(other, range(15), step=C1_MOBILE_DOUBLES_FROM_DAY_7)
        moved = _next_window_forecast_by_campaign(other, 14)["c3"]
    finally:
        other.close()
    assert abs(moved.point / steady.point - 1) < 0.01, "c3's own count barely moves"
    assert _log_reach_above_point(moved) > 1.5 * _log_reach_above_point(steady), (
        "a move seen only in young days must widen other campaigns' next-window ranges"
    )


def test_a_one_day_spike_in_one_campaign_does_not_widen_every_range(ledger):
    for d in range(35):
        ingest_day(ledger, d, step=None, spike=C1_MOBILE_TEN_TIMES_ON_DAY_20)
    assert _log_reach_above_point(_next_window_forecast_by_campaign(ledger, 34)["c3"]) < 0.2, (
        "the few windows holding c1's spike must not set c3's range"
    )


def test_a_large_steady_campaign_is_not_given_small_campaigns_swings(ledger):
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
            ledger,
            pd.DataFrame(rows),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"levels_{d}.csv",
        )
    forecasts = _next_window_forecast_by_campaign(ledger, 34)
    assert _log_reach_above_point(forecasts["small1"]) > 0.3, (
        "a small campaign's weekly swings widen its range"
    )
    assert _log_reach_above_point(forecasts["big1"]) < 0.05, (
        "a large steady campaign's range stays near its Poisson noise, not the small swings"
    )


DEC_1 = date(2025, 12, 1)
OCT_1 = date(2025, 10, 1)
WEEKS_A_YEAR_EARLIER = timedelta(days=364)


def _season_forecasts(ledger, as_of: date) -> dict[str, engine.Estimate]:
    report = engine.run(ledger, as_of=as_of, analyses=(engine.ChangeDetection(),))
    return {e.finding.subject.entity.key: e for e in report.estimates if e.is_prediction}


def _this_window(e: engine.Estimate) -> float:
    return next(
        float(s.values["cur"]) for s in e.finding.evidence.steps if s.code == "change.total"
    )


def test_a_holiday_forecast_moves_as_the_same_weeks_moved_a_year_earlier(ledger):
    turn = DEC_1 - WEEKS_A_YEAR_EARLIER
    ingest_seasonal_history(
        ledger, first=date(2024, 9, 1), as_of=DEC_1, dip_from=turn + timedelta(days=1)
    )
    forecasts = _season_forecasts(ledger, DEC_1)
    assert set(forecasts) == {"s1", "s2"}
    for e in forecasts.values():
        assert e.finding.commitment is not None
        assert e.finding.commitment.stratum in {"shift", "steady", "too_early"}
        assert e.finding.value.point < 0.5 * _this_window(e), (
            "last year's drop over the same weeks must carry into this year's forecast"
        )
        assert e.finding.value.lo <= e.finding.value.point <= e.finding.value.hi
        assert engine.Flag.NO_SEASON_PRECEDENT not in e.finding.flags
    text = explain_text(ledger, next(iter(forecasts.values())).estimate_id)
    assert "a year earlier" in text
    assert "last year's move" in text


def test_a_holiday_week_without_a_year_of_history_keeps_its_level_and_says_so(ledger):
    ingest_seasonal_history(ledger, first=date(2025, 9, 1), as_of=DEC_1, dip_from=None)
    forecasts = _season_forecasts(ledger, DEC_1)
    assert forecasts
    text = explain_text(ledger, next(iter(forecasts.values())).estimate_id)
    assert "no data for the same weeks a year earlier" in text
    for e in forecasts.values():
        assert e.finding.commitment is not None
        assert e.finding.commitment.stratum in {"shift", "steady", "too_early"}
        assert e.finding.value.point == _this_window(e), "no level is guessed without precedent"
        assert engine.Flag.NO_SEASON_PRECEDENT in e.finding.flags


def test_outside_the_holiday_season_last_years_moves_are_ignored(ledger):
    turn = OCT_1 - WEEKS_A_YEAR_EARLIER
    ingest_seasonal_history(
        ledger, first=date(2024, 7, 1), as_of=OCT_1, dip_from=turn + timedelta(days=1)
    )
    for e in _season_forecasts(ledger, OCT_1).values():
        assert e.finding.commitment is not None
        assert e.finding.commitment.stratum in {"shift", "steady", "too_early"}
        assert e.finding.value.point == _this_window(e)
        assert engine.Flag.NO_SEASON_PRECEDENT not in e.finding.flags
