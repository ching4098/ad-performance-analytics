"""Calibration by metric type and cell size (docs/findings/2026-11-calibration.md).

These runs use the synthetic exports in tests/synthetic.py to check behaviour. No number in
the findings comes from them.
"""

from __future__ import annotations

import math
from datetime import timedelta

import pandas as pd
import pytest

from adperf import engine
from tests.synthetic import EPOCH, SHARE_BY_AGE, day, ingest_day

SIZES = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")


def _run(con, days, analyses, *, tiny: bool = False, **kw) -> engine.RunReport:
    report = None
    for d in days:
        ingest_day(con, d, **kw)
        if tiny:
            engine.ingest_rows(
                con,
                _tiny_export(d, **kw),
                platform="generic",
                breakdown=engine.TOTAL,
                known_at=day(d),
                source_file=f"tiny_{d}.csv",
            )
        report = engine.run(con, as_of=day(d), analyses=analyses)
    assert report is not None
    return report


def _tiny_export(d: int, *, late: float = 1.0, late_from: int = 0) -> pd.DataFrame:
    """A campaign with 2 to 4 conversions a day, arriving like the others."""
    rows = []
    for t in range(max(0, d - 7), d + 1):
        share = SHARE_BY_AGE[min(d - t, len(SHARE_BY_AGE) - 1)]
        final = 2.0 + t % 3
        rows.append(
            {
                "date": EPOCH + timedelta(days=t),
                "campaign_id": "tiny",
                "campaign_name": "TINY",
                "clicks": 60.0,
                "impressions": 1500.0,
                "spend": 30.0,
                "conversions": float(round(final * share ** (late if t >= late_from else 1.0))),
            }
        )
    return pd.DataFrame(rows)


def test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(con):
    report = _run(con, range(22), (engine.SegmentRanking(engine.Metric.CTR),))
    corrected = [e for e in report.estimates if e.is_prediction and e.calibration.n_scored >= 20]
    assert corrected and any(e.calibration.widen != 1.0 for e in corrected)
    for e in corrected:
        raw, new = e.finding.value, e.value
        assert new.point == raw.point, "calibration never moves a rate's point"
        clicks = e.finding.commitment.events / raw.point  # expected clicks per unit of rate

        def up(v: float, clicks: float = clicks, p: float = raw.point) -> float:
            return math.log((v * clicks + 0.5) / (p * clicks + 0.5))

        assert up(new.hi) == pytest.approx(e.calibration.widen * up(raw.hi), rel=1e-6)


def test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(con):
    report = _run(con, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    stratum = {}
    for e in report.estimates:
        if e.finding.commitment.stratum == "age=1d":
            stratum[e.finding.subject.entity.key] = e
    big, tiny = stratum["c1"], stratum["tiny"]
    assert big.calibration.n_scored == tiny.calibration.n_scored >= 20
    assert big.calibration.bias == tiny.calibration.bias
    # one stratum, so one bias; each size band's own record sets its range
    assert big.calibration.widen != pytest.approx(tiny.calibration.widen, rel=0.01)

    by_size = engine.track_record(con, as_of=day(25), by="size")
    bands = {r.stratum for r in by_size}
    assert bands <= set(SIZES) and len(bands) >= 2
    assert sum(r.n for r in by_size) == sum(r.n for r in engine.track_record(con, as_of=day(25)))


def test_totals_made_on_a_short_history_are_calibrated_apart(con):
    """With fewer than 14 matured days the days' correlation is learned in-sample and the
    range runs narrow; from then on it is learned forward and is honest raw."""
    _run(con, range(20), (engine.CampaignTotal(),))
    strata = {
        e.finding.commitment.stratum
        for e in engine.run(con, as_of=day(19), analyses=(engine.CampaignTotal(),)).estimates
    }
    assert strata == {"conversions,short_history", "cost_per_conversion,short_history"}
    ingest_day(con, 20)
    strata = {
        e.finding.commitment.stratum
        for e in engine.run(con, as_of=day(20), analyses=(engine.CampaignTotal(),)).estimates
    }
    assert strata == {"conversions", "cost_per_conversion"}


def test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(con):
    """Change detection's next-window forecast has this window's count as its naive
    baseline. That count is no floor on the next window, so calibration may put the
    range below it. With conversions that arrive complete (`late=0`, as in data published
    as final numbers) the count equals the forecast, which is where a floor did harm."""
    nexts = []
    for d in range(70):
        ingest_day(con, d, late=0.0)
        report = engine.run(con, as_of=day(d), analyses=(engine.ChangeDetection(),))
        nexts += [
            e
            for e in report.estimates
            if e.is_prediction and e.calibration.n_scored >= 20 and e.calibration.widen != 1.0
        ]
    assert nexts, "calibration acted on some next-window forecasts"
    assert any(e.value.lo < e.finding.commitment.baselines["naive"] for e in nexts)


def test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(con):
    """A delay forecast's target is a day already partly seen, so a corrected range never
    goes below what was seen."""
    report = _run(con, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    corrected = [
        e
        for e in report.estimates
        if e.is_prediction and (e.calibration.bias, e.calibration.widen) != (1.0, 1.0)
    ]
    assert corrected
    for e in corrected:
        assert e.value.lo >= e.finding.commitment.baselines["naive"]
