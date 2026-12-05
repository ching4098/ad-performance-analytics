from __future__ import annotations

import math
from dataclasses import replace
from datetime import timedelta

import pandas as pd
import pytest

from adperf import engine
from tests.synthetic import EPOCH

DEVICE = engine.Breakdown(("device",))
DAYS = 28
LAST = EPOCH + timedelta(days=DAYS - 1)


def _upload_conversions_every_other_week(ledger) -> None:
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": "a",
            "campaign_name": "A",
            "device": device,
            "clicks": 100.0,
            "spend": 10.0,
            "conversions": conversions if t % 14 == 0 else 0.0,
            "impressions": 2000.0,
        }
        for device, conversions in (("mobile", 30.0), ("desktop", 42.0))
        for t in range(DAYS)
    ]
    engine.ingest_rows(
        ledger,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=DEVICE,
        known_at=LAST,
        source_file="d.csv",
    )


def _cost_forecasts(ledger) -> list[engine.Estimate]:
    _upload_conversions_every_other_week(ledger)
    report = engine.run(ledger, as_of=LAST, analyses=(engine.SegmentRanking(engine.Metric.CPA),))
    forecasts = [e for e in report.estimates if e.is_prediction]
    assert forecasts
    return forecasts


def test_a_cost_forecast_for_a_week_that_may_see_no_conversion_has_a_finite_range(ledger):
    for forecast in _cost_forecasts(ledger):
        assert math.isfinite(forecast.value.lo) and math.isfinite(forecast.value.hi)
        assert 0 < forecast.value.lo <= forecast.value.hi


@pytest.fixture
def interval(ledger):
    return _cost_forecasts(ledger)[0].value


def test_an_actual_off_an_end_only_by_float_rounding_is_inside_the_range(interval):
    actual = 0.1 + 0.2
    assert actual > 0.3
    assert replace(interval, point=0.2, lo=0.1, hi=0.3).contains(actual)
    assert replace(interval, point=0.4, lo=actual * (1 + 1e-15), hi=0.5).contains(actual)


def test_an_actual_clearly_outside_the_range_is_not_inside_it(interval):
    assert not replace(interval, point=0.2, lo=0.1, hi=0.3).contains(0.31)
    assert not replace(interval, point=0.2, lo=0.1, hi=0.3).contains(0.0999)


def _week_spend(forecast: engine.Estimate) -> float:
    [step] = [s for s in forecast.finding.evidence.steps if s.code == "ranking.forecast"]
    return float(step.values["exposure"])


def test_a_cost_forecast_reaches_at_most_one_real_conversions_cost(ledger):
    forecasts = _cost_forecasts(ledger)
    for forecast in forecasts:
        assert forecast.value.hi <= _week_spend(forecast) * (1 + 1e-9)
    assert any(math.isclose(f.value.hi, _week_spend(f), rel_tol=1e-9) for f in forecasts), (
        "a week that may see no conversion is floored at one real conversion, so its cost "
        "range reaches the whole week's spend"
    )
