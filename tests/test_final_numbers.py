from __future__ import annotations

import pandas as pd
import pytest

from adperf import engine
from tests.conftest import explain_data, explain_text
from tests.synthetic import day, day_exports, ingest_day

DAYS = range(16)


def _upload_each_day_once(ledger, d: int) -> None:
    for s in day_exports(d, late=0.0):
        frame = s.frame[pd.to_datetime(s.frame["date"]).dt.date == day(d)]
        engine.ingest_rows(
            ledger,
            frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
        )


def _unmet(report: engine.RunReport, title_part: str) -> list[str]:
    return [
        engine.say.unmet(u)[0].text
        for c in report.capabilities
        if title_part in c.analysis.title
        for u in c.unmet
    ]


def _delay_and_totals(report: engine.RunReport) -> list[engine.Estimate]:
    return [e for e in report.estimates if e.analysis.name in {"delay_forecast", "campaign_total"}]


def test_a_single_upload_says_it_cannot_tell_final_numbers_from_not_yet_uploaded_again(ledger):
    for d in DAYS:
        _upload_each_day_once(ledger, d)
    report = engine.run(ledger, as_of=day(15))
    assert _delay_and_totals(report) == []
    for title in ("early forecast", "recent conversions once late ones arrive"):
        assert _unmet(report, title) == [
            "Every date has been uploaded once, so the engine cannot tell whether late "
            "conversions are still arriving or the numbers are already final. Upload the "
            "same dates again 7 or more days after delivery, holding 200+ conversions in "
            "all: if they have not changed, the engine reports the numbers as final; if they "
            "grew, it forecasts the late ones."
        ]


def test_restated_days_that_did_not_change_are_answered_as_final_numbers(ledger):
    for d in DAYS:
        ingest_day(ledger, d, late=0.0)
    report = engine.run(ledger, as_of=day(15))
    answers = _delay_and_totals(report)
    assert {e.analysis.name for e in answers} == {"delay_forecast", "campaign_total"}
    for e in answers:
        assert e.value.lo == e.value.point
        assert e.value.hi == pytest.approx(e.value.point)
        assert engine.Flag.IMMATURE not in e.finding.flags
        text = explain_text(ledger, e.estimate_id)
        assert "final" in text
        assert "still missing late conversions" not in text
    conversions = [e for e in report.totals if e.finding.metric is engine.Metric.CONVERSIONS]
    assert conversions
    for e in conversions:
        assert e.value.point == e.finding.commitment.baselines["naive"]


def test_restated_days_that_grew_are_not_called_final(ledger):
    for d in DAYS:
        ingest_day(ledger, d)
    report = engine.run(ledger, as_of=day(15))
    answers = _delay_and_totals(report)
    assert answers
    for e in answers:
        assert engine.Flag.IMMATURE in e.finding.flags
        assert "final" not in explain_data(ledger, e.estimate_id).headline.text.split("(")[0]
    assert any(e.value.lo < e.value.hi for e in answers)


@pytest.mark.parametrize("restated", [False, True])
def test_a_forecast_for_final_numbers_is_scored_as_exactly_right(ledger, restated):
    for d in range(26):
        if restated:
            ingest_day(ledger, d, late=0.0)
        else:
            _upload_each_day_once(ledger, d)
        engine.run(ledger, as_of=day(d))
    rows = [
        r
        for r in engine.track_record(ledger, as_of=day(25))
        if r.analysis.name != "segment_ranking"
    ]
    assert bool(rows) is restated
    for r in rows:
        assert r.actual_sum == pytest.approx(r.forecast_sum["raw"])


def test_a_final_number_stays_exact_after_calibration_acts(ledger):
    for d in range(40):
        ingest_day(ledger, d, late=0.0)
        report = engine.run(ledger, as_of=day(d))
    final = [e for e in _delay_and_totals(report) if engine.Flag.FINAL in e.finding.flags]
    assert final
    assert any(e.calibration.n_scored >= 20 for e in final), "calibration has scored final calls"
    for e in final:
        for v in (e.finding.value, e.value):
            assert v.lo == v.point == v.hi
