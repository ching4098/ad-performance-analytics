from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import NamedTuple

import pandas as pd
import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.ledger import connect_ledger
from tests.conftest import explain_data
from tests.synthetic import EPOCH

DEVICE = engine.Breakdown(("device",))


class Cell(NamedTuple):
    clicks_per_day: float
    spend_per_day: float
    conversions_on_day: Callable[[int], float]


CELLS = {
    ("big", "mobile"): Cell(150.0, 10.0, lambda t: 3.0),
    ("big", "desktop"): Cell(100.0, 10.0, lambda t: 2.0),
    ("small", "mobile"): Cell(100.0, 5.0, lambda t: 2.0),
    ("small", "desktop"): Cell(90.0, 5.0, lambda t: float(t % 2)),
}
LAST = EPOCH + timedelta(days=27)


def _upload(ledger, *, impressions: bool = True, names: bool = True) -> None:
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": c,
            **({"campaign_name": c.upper()} if names else {}),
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
        ledger,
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


def test_by_default_segments_are_ranked_by_click_rate_when_the_export_has_impressions(ledger):
    _upload(ledger)
    report = engine.run(ledger, as_of=LAST)
    assert {e.finding.metric for e in _ranked(report).values()} == {engine.Metric.CTR}
    skipped = next(
        c
        for c in report.capabilities
        if "conversion rate" in c.analysis.title and c.scope.breakdown == DEVICE
    )
    assert [(u.code, u.values) for u in skipped.unmet] == [
        (engine.Reason.METRIC_SUBSTITUTED, {"chosen": "ctr"})
    ]
    assert [engine.say.unmet(u)[0].text for u in skipped.unmet] == [
        "Segments are ranked by click rate instead: the export has impressions."
    ]


def test_without_impressions_segments_are_ranked_by_conversion_rate(ledger):
    _upload(ledger, impressions=False)
    report = engine.run(ledger, as_of=LAST)
    assert {e.finding.metric for e in _ranked(report).values()} == {engine.Metric.CVR}


def test_cost_ranking_compares_segments_within_one_campaign(ledger):
    _upload(ledger)
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    ranked = _ranked(report)
    assert ranked[("big", "mobile")].finding.rank == 1, "3.33 per conversion against 5"
    assert ranked[("small", "mobile")].finding.rank == 1, "ranked inside its own campaign"
    assert ranked[("big", "mobile")].value.point == pytest.approx(10 / 3, rel=0.05)
    assert len(report.recommendations) == 1, '"small" has a thin segment, so nothing is said'
    [rec] = report.recommendations
    assert rec.action.startswith(
        'For "BIG", favour device mobile over device desktop (cost per conversion 3.3'
    )


def _named_total_upload(ledger, *, known_at) -> None:
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": c,
            "campaign_name": c.upper(),
            "clicks": sum(cell.clicks_per_day for (k, _), cell in CELLS.items() if k == c),
            "spend": sum(cell.spend_per_day for (k, _), cell in CELLS.items() if k == c),
            "conversions": sum(
                cell.conversions_on_day(t) for (k, _), cell in CELLS.items() if k == c
            ),
        }
        for c in ("big", "small")
        for t in range(28)
    ]
    engine.ingest_rows(
        ledger,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=known_at,
        source_file="total.csv",
    )


def test_a_breakdown_without_a_name_column_takes_the_name_another_upload_gives_the_campaign(
    ledger,
):
    _upload(ledger, names=False)
    _named_total_upload(ledger, known_at=LAST)
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    [rec] = report.recommendations
    assert rec.action.startswith('For "BIG", favour device mobile')
    names = {e.finding.subject.entity.label() for e in _ranked(report).values()}
    assert names == {"BIG", "SMALL"}
    segments = engine.answer_segments(ledger, "big", as_of=LAST)
    assert segments.data.subject.name == "BIG"


def test_when_uploads_give_one_campaign_two_names_the_latest_known_at_wins(ledger):
    _upload(ledger, names=False)
    _named_total_upload(ledger, known_at=LAST - timedelta(days=1))
    renamed = pd.DataFrame(
        [
            {
                "date": EPOCH + timedelta(days=t),
                "campaign_id": "big",
                "campaign_name": "Big renamed",
                "clicks": 250.0,
                "spend": 20.0,
                "conversions": 5.0,
            }
            for t in range(28)
        ]
    )
    engine.ingest_rows(
        ledger,
        renamed,
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=LAST,
        source_file="renamed.csv",
    )
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    assert {
        e.finding.subject.entity.label()
        for e in _ranked(report).values()
        if e.finding.subject.entity.key == "big"
    } == {"Big renamed"}


def test_below_the_floor_a_cost_per_conversion_is_not_shown_or_forecast(ledger):
    _upload(ledger)
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    thin = _ranked(report)[("small", "desktop")]
    assert engine.Flag.THIN in thin.finding.flags
    assert not [
        e
        for e in report.estimates
        if e.is_prediction
        and e.finding.subject.segment.key == "desktop"
        and e.finding.subject.entity.key == "small"
    ]
    assert explain_data(ledger, thin.estimate_id).headline.text == (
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
    ledger = connect_ledger(settings=settings)
    try:
        _upload(ledger)
        answer = _ranked(engine.run(ledger, as_of=LAST))[("big", "mobile")]
    finally:
        ledger.close()
    result = CliRunner().invoke(app, ["explain", answer.estimate_id])
    assert result.exit_code == 0, result.output
    assert result.output == GOLDEN
    run = CliRunner().invoke(app, ["run"]).output
    assert 'For "BIG", favour device mobile over device desktop (click rate 7.48% vs 5.02%).' in run


IMPRESSIONS_PER_CELL_DAY = 100_000


def _exact_click_rate_upload(ledger, click_rate_on_day: Callable[[int], float]) -> None:
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": c,
            "campaign_name": c.upper(),
            "device": dev,
            "impressions": float(IMPRESSIONS_PER_CELL_DAY),
            "clicks": float(round(IMPRESSIONS_PER_CELL_DAY * click_rate_on_day(t))),
            "spend": 10.0,
            "conversions": 1.0,
        }
        for c in ("big", "small")
        for dev in ("mobile", "desktop")
        for t in range(28)
    ]
    engine.ingest_rows(
        ledger,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=DEVICE,
        known_at=LAST,
        source_file="rates.csv",
    )


def _ctr_forecasts(ledger) -> list[engine.Estimate]:
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CTR),))
    return [e for e in report.estimates if e.is_prediction]


def test_a_rate_that_moved_in_the_last_week_is_inside_next_weeks_range(ledger):
    _exact_click_rate_upload(ledger, lambda t: 0.13 if t >= 21 else 0.10)
    forecasts = _ctr_forecasts(ledger)
    assert len(forecasts) == 4
    for e in forecasts:
        assert e.finding.value.point < 0.115, "three weeks at 10% hold the point near 10%"
        assert e.finding.value.hi >= 0.13, "next week's range must reach the last week's 13%"


def test_counts_noisier_than_binomial_get_a_wider_range(ledger, tmp_path):
    def alternating_8_and_12_percent_with_no_drift(t: int) -> float:
        first_and_last_day = (0, 27)
        return 0.10 if t in first_and_last_day else (0.12 if t % 2 else 0.08)

    _exact_click_rate_upload(ledger, lambda t: 0.10)
    smooth = _ctr_forecasts(ledger)[0].finding.value
    other = connect_ledger(tmp_path / "noisy.duckdb")
    try:
        _exact_click_rate_upload(other, alternating_8_and_12_percent_with_no_drift)
        noisy = _ctr_forecasts(other)[0].finding.value
    finally:
        other.close()
    assert noisy.point == pytest.approx(smooth.point, rel=0.01), "both average a 10% click rate"
    assert noisy.hi - noisy.lo > 3 * (smooth.hi - smooth.lo), (
        "day-to-day counts far beyond binomial noise must widen the range"
    )


def _window_range(ledger) -> engine.Interval:
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CTR),))
    return next(e for e in _ranked(report).values()).value


def test_counts_noisier_than_binomial_get_a_wider_window_range_too(ledger, tmp_path):
    def alternating_8_and_12_percent_with_no_drift(t: int) -> float:
        first_and_last_day = (0, 27)
        return 0.10 if t in first_and_last_day else (0.12 if t % 2 else 0.08)

    _exact_click_rate_upload(ledger, lambda t: 0.10)
    smooth = _window_range(ledger)
    other = connect_ledger(tmp_path / "noisy.duckdb")
    try:
        _exact_click_rate_upload(other, alternating_8_and_12_percent_with_no_drift)
        noisy = _window_range(other)
    finally:
        other.close()
    assert noisy.point == pytest.approx(smooth.point, rel=0.01), "both average a 10% click rate"
    assert noisy.hi - noisy.lo > 3 * (smooth.hi - smooth.lo), (
        "the window's own range counts the same extra noise as next week's"
    )


def test_a_click_rate_forecast_is_scored_once_its_week_is_over(ledger):
    _upload(ledger)
    clicks_do_not_arrive_late = 7
    conversions_arrive_late = 14
    for metric, wait in (
        (engine.Metric.CTR, clicks_do_not_arrive_late),
        (engine.Metric.CVR, conversions_arrive_late),
    ):
        report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(metric),))
        targets = {e.finding.commitment.target for e in report.estimates if e.is_prediction}
        assert {t.resolves_on for t in targets} == {LAST + timedelta(days=wait)}, metric


def test_ranked_campaigns_without_names_are_labelled_by_their_key(ledger):
    _upload(ledger, names=False)
    report = engine.run(ledger, as_of=LAST)
    ranked = _ranked(report)
    assert ranked
    assert {e.finding.subject.entity.label() for e in ranked.values()} == {"big", "small"}
    assert not any("nan" in r.action for r in report.recommendations)
