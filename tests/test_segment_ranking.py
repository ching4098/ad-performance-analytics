"""Segment ranking: segments compared within one campaign, on the metric the data supports."""

from __future__ import annotations

from datetime import timedelta

import pandas as pd
import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.warehouse import connect
from tests.synthetic import EPOCH

DEVICE = engine.Breakdown(("device",))
#: (campaign, device) -> (clicks per day, spend per day, conversions on day t)
CELLS = {
    ("big", "mobile"): (150.0, 10.0, lambda t: 3.0),
    ("big", "desktop"): (100.0, 10.0, lambda t: 2.0),
    ("small", "mobile"): (100.0, 5.0, lambda t: 2.0),
    ("small", "desktop"): (90.0, 5.0, lambda t: float(t % 2)),  # 14 in 28 days: under 40
}
LAST = EPOCH + timedelta(days=27)


def _upload(con, *, impressions: bool = True) -> None:
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": c,
            "campaign_name": c.upper(),
            "device": dev,
            "clicks": clicks,
            "spend": spend,
            "conversions": conv(t),
            **({"impressions": 2000.0} if impressions else {}),
        }
        for (c, dev), (clicks, spend, conv) in CELLS.items()
        for t in range(28)
    ]
    engine.ingest_rows(
        con,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=DEVICE,
        known_at=LAST,
        source_file="device.csv",
    )


def _ranked(report: engine.RunReport) -> dict[tuple[str, str], engine.Estimate]:
    return {
        (e.finding.subject.entity.key, e.finding.subject.segment.key): e
        for e in report.estimates
        if e.finding.rank is not None
    }


def test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions(con):
    _upload(con)
    report = engine.run(con, as_of=LAST)
    assert {e.finding.metric for e in _ranked(report).values()} == {engine.Metric.CTR}
    skipped = next(
        c
        for c in report.capabilities
        if "conversion rate" in c.analysis.title and c.scope.breakdown == DEVICE
    )
    assert skipped.unmet == (
        "Segments are ranked by click rate instead: the export has impressions.",
    )


def test_without_impressions_segments_are_ranked_by_conversion_rate(con):
    _upload(con, impressions=False)
    report = engine.run(con, as_of=LAST)
    assert {e.finding.metric for e in _ranked(report).values()} == {engine.Metric.CVR}


def test_cost_ranking_compares_segments_within_one_campaign(con):
    _upload(con)
    report = engine.run(con, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    ranked = _ranked(report)
    assert ranked[("big", "mobile")].finding.rank == 1  # 3.33 per conversion against 5
    assert ranked[("small", "mobile")].finding.rank == 1  # ranked inside its own campaign
    assert ranked[("big", "mobile")].value.point == pytest.approx(10 / 3, rel=0.05)
    [rec] = report.recommendations  # "small" has a thin segment, so nothing is said there
    assert rec.action.startswith(
        'For "BIG", favour device mobile over device desktop (cost per conversion 3.3'
    )


def test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(con):
    _upload(con)
    report = engine.run(con, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    thin = _ranked(report)[("small", "desktop")]
    assert engine.Flag.THIN in thin.finding.flags
    assert not [
        e
        for e in report.estimates
        if e.is_prediction
        and e.finding.subject.segment.key == "desktop"
        and e.finding.subject.entity.key == "small"
    ]
    assert engine.explain(con, thin.estimate_id).headline == (
        "For SMALL, device desktop: not enough data yet for a cost per conversion. "
        "14 conversions from 01 Jan to 28 Jan; it takes 40."
    )


GOLDEN = """\
For BIG, device mobile ranks 1 on click rate: 7.48% from 01 Jan to 28 Jan (80% range 7.34% \
to 7.62%).
  - 4,200 clicks from 56,000 impressions in this cell (7.50%).
  - Its overall rate and the segment's overall rate predict 7.10% here (a prior worth 3,475 \
impressions).
  - The estimate puts 94% of its weight on the cell's own data.
"""


def test_explain_text_of_a_default_ranking_answer(settings):
    con = connect(settings=settings)
    try:
        _upload(con)
        answer = _ranked(engine.run(con, as_of=LAST))[("big", "mobile")]
    finally:
        con.close()
    result = CliRunner().invoke(app, ["explain", answer.estimate_id])
    assert result.exit_code == 0, result.output
    assert result.output == GOLDEN
    run = CliRunner().invoke(app, ["run"]).output
    assert 'For "BIG", favour device mobile over device desktop (click rate 7.48% vs 5.02%).' in run


def _rate_upload(con, rate) -> None:
    """Two campaigns x two devices, 28 days, 100,000 impressions a cell-day, clicks at
    `rate(t)` on day t. Every count is exact, so nothing varies by chance."""
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": c,
            "campaign_name": c.upper(),
            "device": dev,
            "impressions": 100_000.0,
            "clicks": float(round(100_000 * rate(t))),
            "spend": 10.0,
            "conversions": 1.0,
        }
        for c in ("big", "small")
        for dev in ("mobile", "desktop")
        for t in range(28)
    ]
    engine.ingest_rows(
        con,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=DEVICE,
        known_at=LAST,
        source_file="rates.csv",
    )


def _ctr_forecasts(con) -> list[engine.Estimate]:
    report = engine.run(con, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CTR),))
    return [e for e in report.estimates if e.is_prediction]


def test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(con):
    """Click rate 10% for three weeks, then 13%. Next week's range must reach the latest
    week's rate: drift is measured as a forecast reaches, the last week against the days
    before, not between the window's halves, which dilute the move."""
    _rate_upload(con, lambda t: 0.13 if t >= 21 else 0.10)
    forecasts = _ctr_forecasts(con)
    assert len(forecasts) == 4
    for e in forecasts:
        assert e.finding.value.point < 0.115
        assert e.finding.value.hi >= 0.13


def test_counts_noisier_than_binomial_get_a_wider_range(con, tmp_path):
    """The same 10% click rate, smooth or alternating 8% and 12% day by day. Alternate days
    show the counts vary far beyond binomial noise, so the forecast range is wider. The
    first and last days sit at 10%, so the last week's rate equals the earlier days' and no
    drift is seen: the width comes from the noise alone."""
    _rate_upload(con, lambda t: 0.10)
    smooth = _ctr_forecasts(con)[0].finding.value
    other = connect(tmp_path / "noisy.duckdb")
    try:
        _rate_upload(other, lambda t: 0.10 if t in (0, 27) else (0.12 if t % 2 else 0.08))
        noisy = _ctr_forecasts(other)[0].finding.value
    finally:
        other.close()
    assert noisy.point == pytest.approx(smooth.point, rel=0.01)
    assert noisy.hi - noisy.lo > 3 * (smooth.hi - smooth.lo)


def test_a_click_rate_forecast_is_scored_once_its_week_is_over(con):
    """Clicks do not arrive late, so a click-rate forecast resolves the day after its week;
    a conversion-rate forecast waits for late conversions."""
    _upload(con)
    for metric, wait in ((engine.Metric.CTR, 7), (engine.Metric.CVR, 14)):
        report = engine.run(con, as_of=LAST, analyses=(engine.SegmentRanking(metric),))
        targets = {e.finding.commitment.target for e in report.estimates if e.is_prediction}
        assert {t.resolves_on for t in targets} == {LAST + timedelta(days=wait)}, metric
