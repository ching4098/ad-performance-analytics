from __future__ import annotations

import math
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from adperf import engine
from tests.synthetic import EPOCH, SHARE_BY_AGE, day, ingest_day

SIZES = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")
CONVERSIONS_ARRIVE_COMPLETE = 0.0


def _run(ledger, days, analyses, *, tiny: bool = False, **kw) -> engine.RunReport:
    report = None
    for d in days:
        ingest_day(ledger, d, **kw)
        if tiny:
            engine.ingest_rows(
                ledger,
                _tiny_campaign_export(d, **kw),
                platform="generic",
                breakdown=engine.TOTAL,
                known_at=day(d),
                source_file=f"tiny_{d}.csv",
            )
        report = engine.run(ledger, as_of=day(d), analyses=analyses)
    assert report is not None
    return report


def _tiny_campaign_export(d: int, *, late: float = 1.0, late_from: int = 0) -> pd.DataFrame:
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


def test_a_rate_keeps_its_point_and_its_range_moves_on_the_click_count(ledger):
    report = _run(ledger, range(22), (engine.SegmentRanking(engine.Metric.CTR),))
    corrected = [e for e in report.estimates if e.is_prediction and e.calibration.n_scored >= 20]
    assert corrected and any(e.calibration.widen != 1.0 for e in corrected)
    for e in corrected:
        raw, new = e.finding.value, e.value
        assert new.point == raw.point, "calibration never moves a rate's point"
        expected_clicks_per_unit_rate = e.finding.commitment.events / raw.point

        def up(
            v: float, clicks: float = expected_clicks_per_unit_rate, p: float = raw.point
        ) -> float:
            return math.log((v * clicks + 0.5) / (p * clicks + 0.5))

        assert up(new.hi) == pytest.approx(e.calibration.widen * up(raw.hi), rel=1e-6)


def test_forecasts_of_different_sizes_in_one_stratum_get_their_own_range(ledger):
    report = _run(ledger, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    stratum = {}
    for e in report.estimates:
        if e.finding.commitment.stratum == "age=1d":
            stratum[e.finding.subject.entity.key] = e
    big, tiny = stratum["c1"], stratum["tiny"]
    assert big.calibration.n_scored == tiny.calibration.n_scored >= 20
    assert big.calibration.bias == tiny.calibration.bias, "one stratum, so one bias"
    assert big.calibration.widen != pytest.approx(tiny.calibration.widen, rel=0.01), (
        "each size band's own record sets its range"
    )

    by_size = engine.track_record(ledger, as_of=day(25), by="size")
    bands = {r.stratum for r in by_size}
    assert bands <= set(SIZES) and len(bands) >= 2
    assert sum(r.n for r in by_size) == sum(r.n for r in engine.track_record(ledger, as_of=day(25)))


@pytest.mark.parametrize("by", ["stratum", "size"])
def test_the_track_record_equals_the_scorecard_of_every_scored_forecast(ledger, by):
    _run(ledger, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    expected = engine.scorecard(engine.scores(ledger, as_of=day(25)), by=by)
    assert expected
    assert engine.track_record(ledger, as_of=day(25), by=by) == expected


@pytest.mark.parametrize("by", ["stratum", "size"])
def test_a_baseline_missing_from_some_forecasts_is_left_out_of_the_scorecard(ledger, by):
    _run(ledger, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    ledger.execute(
        "UPDATE engine.estimates SET baselines = "
        "map_from_entries(list_filter(map_entries(baselines), lambda x: x.key <> 'pooled_curve')) "
        "WHERE hash(estimate_id) % 2 = 0"
    )
    expected = engine.scorecard(engine.scores(ledger, as_of=day(25)), by=by)
    assert expected
    assert engine.track_record(ledger, as_of=day(25), by=by) == expected


def test_a_track_record_with_nothing_scored_is_empty(ledger):
    _run(ledger, range(12), (engine.DelayForecast(),))
    assert engine.track_record(ledger, as_of=day(2)) == []
    assert engine.track_record(ledger, as_of=day(2), by="size") == []


def test_totals_made_on_a_short_history_are_calibrated_apart(ledger):
    _run(ledger, range(20), (engine.CampaignTotal(),))
    strata = {
        e.finding.commitment.stratum
        for e in engine.run(ledger, as_of=day(19), analyses=(engine.CampaignTotal(),)).estimates
    }
    assert strata == {"conversions,short_history", "cost_per_conversion,short_history"}, (
        "totals made on under 14 matured days are calibrated in their own stratum"
    )
    ingest_day(ledger, 20)
    strata = {
        e.finding.commitment.stratum
        for e in engine.run(ledger, as_of=day(20), analyses=(engine.CampaignTotal(),)).estimates
    }
    assert strata == {"conversions", "cost_per_conversion"}, (
        "from 14 matured days on, totals are calibrated in the main strata"
    )


def test_a_forecast_of_a_later_window_is_not_floored_at_this_windows_count(ledger):
    nexts = []
    for d in range(70):
        ingest_day(ledger, d, late=CONVERSIONS_ARRIVE_COMPLETE)
        report = engine.run(ledger, as_of=day(d), analyses=(engine.ChangeDetection(),))
        nexts += [
            e
            for e in report.estimates
            if e.is_prediction and e.calibration.n_scored >= 20 and e.calibration.widen != 1.0
        ]
    assert nexts, "calibration acted on some next-window forecasts"
    assert any(e.value.lo < e.finding.commitment.baselines["naive"] for e in nexts), (
        "this window's count is no floor on a next-window range"
    )


def test_a_count_keeps_its_floor_when_its_target_is_already_partly_seen(ledger):
    report = _run(ledger, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    corrected = [
        e
        for e in report.estimates
        if e.is_prediction and (e.calibration.bias, e.calibration.widen) != (1.0, 1.0)
    ]
    assert corrected
    for e in corrected:
        assert e.value.lo >= e.finding.commitment.baselines["naive"], (
            "a corrected delay-forecast range never goes below what was already seen"
        )


def _calibrated_predictions(report):
    return [
        e
        for e in report.estimates
        if e.is_prediction and (e.calibration.bias, e.calibration.widen) != (1.0, 1.0)
    ]


def _is_whole(x: float) -> bool:
    return math.isclose(x, round(x), abs_tol=1e-9)


def test_a_count_range_reads_as_whole_counts_raw_and_corrected(ledger):
    report = _run(ledger, range(26), (engine.DelayForecast(),), tiny=True, late=2.0, late_from=8)
    counts = _calibrated_predictions(report)
    assert counts, "calibration acted on some count forecasts"
    for e in counts:
        for end in (e.finding.value.lo, e.finding.value.hi, e.value.lo, e.value.hi):
            assert _is_whole(end), "a count range starts and ends on a whole number"


def test_a_later_window_count_range_reads_as_whole_counts(ledger):
    nexts = []
    for d in range(70):
        ingest_day(ledger, d, late=CONVERSIONS_ARRIVE_COMPLETE)
        report = engine.run(ledger, as_of=day(d), analyses=(engine.ChangeDetection(),))
        nexts += _calibrated_predictions(report)
    assert nexts
    for e in nexts:
        assert _is_whole(e.value.lo) and _is_whole(e.value.hi)
        assert _is_whole(e.finding.value.lo) and _is_whole(e.finding.value.hi)


def _tiny_export_where_even_days_arrive_complete(d: int) -> pd.DataFrame:
    frame = _tiny_campaign_export(d)
    for i, t in enumerate(range(max(0, d - 7), d + 1)):
        if t % 2 == 0:
            frame.loc[i, "conversions"] = float(2 + t % 3)
    return frame


def test_an_outcome_equal_to_the_count_already_seen_is_never_just_outside_the_corrected_range(
    ledger,
):
    corrected = []
    for d in range(30):
        ingest_day(ledger, d, late=2.0, late_from=0)
        engine.ingest_rows(
            ledger,
            _tiny_export_where_even_days_arrive_complete(d),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"tiny_{d}.csv",
        )
        report = engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(),))
        corrected += _calibrated_predictions(report)
    assert len(corrected) >= 100, "calibration acted on many forecasts"
    for e in corrected:
        seen = e.finding.commitment.baselines["naive"]
        assert not seen < e.value.lo < seen + 1, (
            "a day that gains nothing ends at the count already seen, so a range cannot start "
            "between that count and the next whole one"
        )


def _many_small_campaigns_export(d: int, *, campaigns: int, late: float, late_from: int):
    rows = []
    for t in range(max(0, d - 7), d + 1):
        share = SHARE_BY_AGE[min(d - t, len(SHARE_BY_AGE) - 1)]
        for k in range(campaigns):
            final = 2.0 + (t + k) % 3
            rows.append(
                {
                    "date": EPOCH + timedelta(days=t),
                    "campaign_id": f"s{k}",
                    "campaign_name": f"S{k}",
                    "clicks": 60.0,
                    "impressions": 1500.0,
                    "spend": 30.0,
                    "conversions": float(round(final * share ** (late if t >= late_from else 1.0))),
                }
            )
    return pd.DataFrame(rows)


def test_a_bias_in_small_counts_is_fitted_not_forgiven_by_the_whole_number_cell(ledger):
    report = None
    for d in range(28):
        engine.ingest_rows(
            ledger,
            _many_small_campaigns_export(d, campaigns=12, late=2.0, late_from=10),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"small_{d}.csv",
        )
        report = engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(),))
    assert report is not None
    rows = {r.stratum: r for r in engine.track_record(ledger, as_of=day(27))}
    raw_gap = rows["age=4d"].actual_sum - rows["age=4d"].forecast_sum["raw"]
    assert raw_gap > 0, "the raw forecast runs low on these small counts"
    fitted = max(
        e.calibration.bias
        for e in report.estimates
        if e.is_prediction and e.finding.commitment.stratum == "age=4d"
    )
    assert fitted > 1.1, "calibration learns the shortfall instead of reading it as within a cell"


def _skewed_small_campaigns_export(d: int, *, campaigns: int):
    rows = []
    for t in range(max(0, d - 7), d + 1):
        share = SHARE_BY_AGE[min(d - t, len(SHARE_BY_AGE) - 1)]
        for k in range(campaigns):
            final = 30.0 if k % 4 == 0 else 1.0
            rows.append(
                {
                    "date": EPOCH + timedelta(days=t),
                    "campaign_id": f"s{k}",
                    "campaign_name": f"S{k}",
                    "clicks": 60.0,
                    "impressions": 1500.0,
                    "spend": 30.0,
                    "conversions": float(round(final * share ** (2.0 if t >= 10 else 1.0))),
                }
            )
    return pd.DataFrame(rows)


def test_corrected_campaign_totals_are_not_biased_low_on_skewed_small_counts(ledger):
    report = None
    for d in range(26):
        engine.ingest_rows(
            ledger,
            _skewed_small_campaigns_export(d, campaigns=16),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"skewed_{d}.csv",
        )
        report = engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(),))
    assert report is not None
    rows = {r.stratum: r for r in engine.track_record(ledger, as_of=day(25))}
    for age in (2, 3):
        row = rows[f"age={age}d"]
        assert row.actual_sum > row.forecast_sum["raw"], (
            "the raw forecast runs low on these campaigns"
        )
    fitted = {
        age: max(
            e.calibration.bias
            for e in report.estimates
            if e.is_prediction and e.finding.commitment.stratum == f"age={age}d"
        )
        for age in (2, 3)
    }
    assert all(bias > 1.0 for bias in fitted.values()), (
        "the fitted bias recovers the total, which a few large campaigns dominate"
    )


def _few_campaigns_convert_export(d: int, *, campaigns: int, converting: int):
    rows = []
    for t in range(max(0, d - 7), d + 1):
        share = SHARE_BY_AGE[min(d - t, len(SHARE_BY_AGE) - 1)]
        for k in range(campaigns):
            final = 40.0 if k < converting else 0.0
            rows.append(
                {
                    "date": EPOCH + timedelta(days=t),
                    "campaign_id": f"z{k}",
                    "campaign_name": f"Z{k}",
                    "clicks": 60.0,
                    "impressions": 1500.0,
                    "spend": 30.0,
                    "conversions": float(round(final * share)),
                }
            )
    return pd.DataFrame(rows)


def test_a_stratum_where_nothing_ever_converted_gets_a_real_bounded_bias(ledger):
    report = None
    for d in range(40):
        engine.ingest_rows(
            ledger,
            _few_campaigns_convert_export(d, campaigns=12, converting=3),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=day(d),
            source_file=f"zero_{d}.csv",
        )
        report = engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(),))
    assert report is not None
    unseen = [
        e
        for e in report.estimates
        if e.is_prediction and "none_seen" in e.finding.commitment.stratum
    ]
    assert unseen
    assert all(e.calibration.n_scored >= 20 for e in unseen)
    assert all(0.1 < e.calibration.bias < 1.0 for e in unseen), (
        "an all-zero stratum is fitted from its zero outcomes, not floored toward zero"
    )


_DELAY = engine.AnalysisKey("delay_forecast", 6, "horizon=7")
_MISSES = (6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 9.0, 11.0, 13.0, 10.0)


def _scores(stratum: str, n: int, *, settled: bool) -> list[engine.Score]:
    out = []
    for i in range(n):
        actual = 10.0 if settled else _MISSES[i % len(_MISSES)]
        lo, hi = (9.0, 11.0) if settled else (8.0, 12.0)
        out.append(
            engine.Score(
                estimate_id=f"{stratum}-{i}",
                analysis=_DELAY,
                stratum=stratum,
                as_of=EPOCH,
                resolved_on=EPOCH,
                actual=actual,
                raw=engine.Interval(10.0, lo, hi, 0.8),
                corrected=engine.Interval(10.0, lo, hi, 0.8),
                baselines={"naive": 5.0},
                metric=engine.Metric.CONVERSIONS,
                events=50.0,
            )
        )
    return out


def _table(scores: list[engine.Score]) -> engine.calibration.ScoreTable:
    def column(values, dtype=float):
        return np.array(list(values), dtype=dtype)

    return engine.calibration.ScoreTable(
        analysis=column((str(s.analysis) for s in scores), object),
        stratum=column((s.stratum for s in scores), object),
        size=column((engine.calibration.size_band(s.events) for s in scores), object),
        metric=column((s.metric.name for s in scores), object),
        events=column(s.events or 0.0 for s in scores),
        has_events=column((s.events is not None for s in scores), bool),
        actual=column(s.actual for s in scores),
        level=column(s.raw.level for s in scores),
        raw_point=column(s.raw.point for s in scores),
        raw_lo=column(s.raw.lo for s in scores),
        raw_hi=column(s.raw.hi for s in scores),
        point=column(s.corrected.point for s in scores),
        lo=column(s.corrected.lo for s in scores),
        hi=column(s.corrected.hi for s in scores),
        baselines={"naive": column(s.baselines["naive"] for s in scores)},
    )


def test_the_newest_stratum_is_not_dragged_down_by_settled_strata_in_its_size_band():
    scores = (
        _scores("age=0d", 100, settled=False)
        + _scores("age=1d", 100, settled=False)
        + _scores("age=0d,none_seen", 100, settled=False)
        + _scores("age=5d", 1200, settled=True)
    )
    fitted = engine.calibration.calibrate(_table(scores))
    newest = fitted.for_(_DELAY, "age=0d", 50.0)
    one_day_old = fitted.for_(_DELAY, "age=1d", 50.0)
    unseen = fitted.for_(_DELAY, "age=0d,none_seen", 50.0)
    assert newest.widen > 5 * one_day_old.widen, (
        "age 0 takes its own size factor, shrunk toward the pooled one"
    )
    assert unseen.widen == one_day_old.widen, (
        "only the newest stratum with something seen is exempt"
    )


def test_the_delay_forecast_names_its_newest_stratum_as_calibration_expects(ledger):
    report = _run(ledger, range(12), (engine.DelayForecast(),))
    strata = {e.finding.commitment.stratum for e in report.estimates if e.is_prediction}
    assert engine.calibration.NEWEST_STRATUM in strata
