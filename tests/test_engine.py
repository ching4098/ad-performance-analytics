from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from adperf import engine
from adperf.build import run_build
from adperf.config import get_settings
from adperf.errors import Refusal
from adperf.ledger import Mode, open_ledger
from tests.conftest import explain_data, explain_text
from tests.synthetic import (
    CAMPAIGNS,
    DEVICES,
    day,
    day_exports,
    ingest_day,
    slow_campaign_export,
)

ROOT = Path(__file__).resolve().parents[1]


def _cell(ledger, as_of: date, breakdown: str = "") -> list[tuple]:
    return ledger.execute(
        "SELECT segment, conversions FROM engine.delivery_as_of(?) WHERE breakdown = ? "
        "ORDER BY segment",
        [as_of, breakdown],
    ).fetchall()


def _one_cell(conversions: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": [date(2026, 3, 1)],
            "campaign_id": ["c1"],
            "clicks": [100.0],
            "conversions": [conversions],
        }
    )


def test_a_cell_uploaded_three_times_reads_back_as_it_was_on_each_date(ledger):
    for known, conversions in [
        (date(2026, 3, 2), 4),
        (date(2026, 3, 5), 9),
        (date(2026, 3, 9), 12),
    ]:
        engine.ingest_rows(
            ledger,
            _one_cell(conversions),
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=known,
            source_file="x.csv",
        )
    assert _cell(ledger, date(2026, 3, 1)) == []
    assert _cell(ledger, date(2026, 3, 3)) == [("", 4.0)]
    assert _cell(ledger, date(2026, 3, 7)) == [("", 9.0)]
    assert _cell(ledger, date(2026, 3, 30)) == [("", 12.0)]


def test_same_upload_twice_writes_once(ledger):
    first = engine.ingest_rows(
        ledger,
        _one_cell(4),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=date(2026, 3, 2),
        source_file="x.csv",
    )
    again = engine.ingest_rows(
        ledger,
        _one_cell(4),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=date(2026, 3, 2),
        source_file="x.csv",
    )
    assert (first.rows, again.rows) == (1, 0) and first.upload_id == again.upload_id


def test_rows_colliding_on_a_cell_are_refused_with_the_fix(ledger, tmp_path):
    export = tmp_path / "by_audience.csv"
    export.write_text(
        "Day,Campaign name,Audience,Impressions,Link clicks,Amount spent,Purchases\n"
        "2026-03-01,Spring,lookalike,1000,50,100,5\n"
        "2026-03-01,Spring,retarget,800,60,90,9\n",
        encoding="utf-8",
    )
    prepared = engine.prepare_upload(
        export, platform="meta", known_at=date(2026, 3, 2), today=date(2026, 12, 9)
    )
    assert prepared.level is engine.PreviewLevel.BLOCK
    message = str(prepared.quality.issues[-1].detail)
    assert "2 rows share a day and an ad" in message
    assert '--dimension x_audience="Audience"' in message
    with pytest.raises(Refusal):
        engine.commit_upload(ledger, prepared, today=prepared.known_at)
    assert ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone()[0] == 0

    fixed = engine.prepare_upload(
        export,
        platform="meta",
        known_at=date(2026, 3, 2),
        dimensions={"x_audience": "Audience"},
        today=date(2026, 12, 9),
    )
    report = engine.commit_upload(ledger, fixed, today=fixed.known_at)
    assert report.rows == 2 and report.breakdown.key == "x_audience"
    assert _cell(ledger, date(2026, 3, 2), "x_audience") == [("lookalike", 5.0), ("retarget", 9.0)]


def test_a_device_file_and_a_total_file_are_never_summed(warehouse):
    totals = pd.DataFrame(
        {"date": [date(2026, 3, 1)], "campaign_id": ["c1"], "spend": [100.0], "conversions": [10.0]}
    )
    devices = pd.DataFrame(
        {
            "date": [date(2026, 3, 1)] * 2,
            "campaign_id": ["c1"] * 2,
            "device": ["mobile", "desktop"],
            "spend": [70.0, 30.0],
            "conversions": [6.0, 4.0],
        }
    )
    engine.ingest_rows(
        warehouse,
        totals,
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=date(2026, 3, 2),
        source_file="total.csv",
    )
    engine.ingest_rows(
        warehouse,
        devices,
        platform="generic",
        breakdown=engine.Breakdown(("device",)),
        known_at=date(2026, 3, 2),
        source_file="device.csv",
    )
    run_build(warehouse)
    assert warehouse.execute(
        "SELECT sum(spend), sum(conversions) FROM marts.fct_ad_delivery_daily"
    ).fetchone() == (100.0, 10.0)
    assert _cell(warehouse, date(2026, 3, 2), "device") == [("desktop", 4.0), ("mobile", 6.0)]


def _run_days(ledger, days, analyses=engine.ANALYSES, **kw) -> engine.RunReport:
    report = None
    for d in days:
        ingest_day(ledger, d, **kw)
        report = engine.run(ledger, as_of=day(d), analyses=analyses)
    assert report is not None
    return report


def test_rerunning_a_day_logs_nothing_new(ledger):
    first = _run_days(ledger, range(9))
    again = engine.run(ledger, as_of=day(8))
    assert first.newly_logged > 0 and again.newly_logged == 0
    assert {e.estimate_id for e in again.estimates} == {e.estimate_id for e in first.estimates}
    assert not again.quality.issues


def test_a_backdated_upload_does_not_rewrite_the_answer_that_stood(ledger):
    first = _run_days(ledger, range(10))
    for s in day_exports(8, extra_conversions_per_cell=5):
        engine.ingest_rows(
            ledger,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file="late.csv",
        )
    rerun = engine.run(ledger, as_of=day(9))
    assert rerun.newly_logged == 0
    assert [i.code for i in rerun.quality.issues] == [engine.IssueCode.BACKFILL_DRIFT]
    assert {e.estimate_id for e in rerun.estimates} == {e.estimate_id for e in first.estimates}


def _answers(report: engine.RunReport) -> list[tuple]:
    return sorted((e.estimate_id, e.value.point, e.value.lo, e.value.hi) for e in report.estimates)


def test_a_run_never_sees_uploads_known_after_its_day(settings, tmp_path):
    clean = open_ledger(get_settings(), Mode.read, path=tmp_path / "clean.duckdb").con
    altered = open_ledger(get_settings(), Mode.read, path=tmp_path / "altered.duckdb").con
    try:
        for d in range(10):
            ingest_day(clean, d)
            ingest_day(altered, d, extra_conversions_per_cell=7 if d > 6 else 0)
        for ledger in (clean, altered):
            for d in range(6):
                engine.run(ledger, as_of=day(d))
        a, b = engine.run(clean, as_of=day(6)), engine.run(altered, as_of=day(6))
        assert a.estimates and _answers(a) == _answers(b)
        assert (
            engine.run(clean, as_of=day(9)).snapshot_id
            != engine.run(altered, as_of=day(9)).snapshot_id
        )
    finally:
        clean.close()
        altered.close()


def test_the_engine_never_reads_the_wall_clock():
    clock = re.compile(r"date\.today|datetime\.now|datetime\.utcnow|time\.time\b")
    offenders = [
        f"{p.name}:{i}"
        for p in (ROOT / "src" / "adperf" / "engine").glob("*.py")
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if clock.search(line)
    ]
    assert offenders == []


def test_nothing_outside_the_engine_imports_its_private_modules():
    private = re.compile(r"(from|import)\s+adperf\.engine\._|from\s+adperf\.engine\s+import\s+_")
    engine_dir = ROOT / "src" / "adperf" / "engine"
    offenders = [
        str(p.relative_to(ROOT))
        for folder in ("src", "scripts", "tests")
        for p in (ROOT / folder).rglob("*.py")
        if engine_dir not in p.parents and private.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


CONVERSIONS_ARRIVE_LATER_FROM_DAY_8 = {"late": 2.0, "late_from": 8}


def test_forecasts_are_scored_and_the_score_corrects_the_next_run(ledger):
    last = _run_days(ledger, range(26), **CONVERSIONS_ARRIVE_LATER_FROM_DAY_8)
    record = {r.stratum: r for r in engine.track_record(ledger, as_of=day(25))}
    assert record["age=1d"].n >= 20
    forecasts = [e for e in last.estimates if e.analysis.name == "delay_forecast"]
    corrected = [e for e in forecasts if e.calibration.n_scored >= 20]
    assert corrected and all(e.calibration.bias > 1 for e in corrected)
    assert all(e.value.point > e.finding.value.point for e in corrected)

    late = engine.track_record(ledger, as_of=day(25))
    assert sum(r.median_ape_corrected for r in late) < sum(r.median_ape_raw for r in late)
    text = explain_text(ledger, corrected[0].estimate_id)
    assert "earlier forecasts" in text and "scaled by" in text


def _forget_remembered_scores(ledger) -> None:
    ledger.execute("DELETE FROM engine.score_memo")


def test_remembered_scores_equal_a_full_recompute_on_any_day(ledger):
    _run_days(ledger, range(26), **CONVERSIONS_ARRIVE_LATER_FROM_DAY_8)
    back_in_time_forward_and_back_again = (25, 12, 18, 9, 25)
    for d in back_in_time_forward_and_back_again:
        remembered = engine.track_record(ledger, as_of=day(d))
        again = engine.run(ledger, as_of=day(d))
        assert again.newly_logged == 0 and not again.quality.issues, (
            "remembered scores must give the calibration used when the day was first run"
        )
        _forget_remembered_scores(ledger)
        assert engine.track_record(ledger, as_of=day(d)) == remembered

    before = engine.track_record(ledger, as_of=day(25))
    for s in day_exports(8, extra_conversions_per_cell=5):
        engine.ingest_rows(
            ledger,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file="late.csv",
        )
    remembered = engine.track_record(ledger, as_of=day(25))
    assert remembered != before, "a backdated upload changes outcomes resolved on day 8"
    _forget_remembered_scores(ledger)
    assert engine.track_record(ledger, as_of=day(25)) == remembered


def _c1_rows_as_campaign_solo(s: engine.DatedRows) -> pd.DataFrame:
    return s.frame[s.frame["campaign_id"] == "c1"].assign(campaign_id="solo")


def test_remembered_scores_follow_a_change_of_cut(ledger):
    for d in range(20):
        ingest_day(ledger, d)
        device = day_exports(d)[1]
        engine.ingest_rows(
            ledger,
            _c1_rows_as_campaign_solo(device),
            platform="generic",
            breakdown=device.breakdown,
            known_at=device.known_at,
            source_file=f"solo_{d}.csv",
        )
        engine.run(ledger, as_of=day(d))
    scored_from_the_device_cut = engine.track_record(ledger, as_of=day(19))
    total = day_exports(19)[0]
    engine.ingest_rows(
        ledger,
        _c1_rows_as_campaign_solo(total),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=total.known_at,
        source_file="solo_total.csv",
    )
    remembered = engine.track_record(ledger, as_of=day(19))
    assert remembered != scored_from_the_device_cut, (
        "a total upload for solo moves every solo outcome to the total cut"
    )
    _forget_remembered_scores(ledger)
    assert engine.track_record(ledger, as_of=day(19)) == remembered


def test_segment_answers_are_scored_against_the_cells_later_rate(ledger):
    _run_days(ledger, range(22))
    record = [
        r
        for r in engine.track_record(ledger, as_of=day(21))
        if r.analysis.name == "segment_ranking"
    ]
    assert record and sum(r.n for r in record) >= 8 * 7
    assert all({"naive", "segment"} <= set(r.median_ape_baselines) for r in record)

    forecast = next(
        e
        for e in engine.run(ledger, as_of=day(21)).estimates
        if e.is_prediction and e.analysis.name == "segment_ranking"
    )
    target = forecast.finding.commitment.target
    assert (target.date_from, target.date_to) == (day(22), day(28))
    assert target.resolves_on == day(28), "clicks do not arrive late: read once the week ends"
    text = explain_data(ledger, forecast.estimate_id).headline.text
    assert text.startswith("For C") and "click rate from 23 Jan to 29 Jan about" in text


def _segment_answers(report: engine.RunReport) -> tuple[dict, dict]:
    def cell(e: engine.Estimate) -> tuple[str, str]:
        return e.finding.subject.entity.key, e.finding.subject.segment.key

    ranked = {cell(e): e for e in report.estimates if e.finding.rank is not None}
    ahead = {
        cell(e): e
        for e in report.estimates
        if e.is_prediction and e.analysis.name == "segment_ranking"
    }
    return ranked, ahead


def test_recent_days_missing_late_conversions_do_not_drag_a_segment_rate_down(ledger):
    ranked, ahead = _segment_answers(
        _run_days(ledger, range(21), analyses=(engine.SegmentRanking(engine.Metric.CVR),))
    )
    true = {(c, dev): cvr[dev] for c, (_, cvr) in CAMPAIGNS.items() for dev in DEVICES}
    engine_ratio = np.mean([ranked[k].value.point / true[k] for k in true])
    naive_ratio = np.mean([ahead[k].finding.commitment.baselines["naive"] / true[k] for k in true])
    assert naive_ratio < 0.95, "the raw rate counts clicks whose conversions have not arrived"
    assert abs(engine_ratio - 1) < 0.03


def test_next_weeks_range_is_wider_than_the_windows_and_says_why(ledger):
    ranked, ahead = _segment_answers(_run_days(ledger, range(21)))
    assert ranked.keys() == ahead.keys()
    for k, answer in ranked.items():
        forecast = ahead[k].finding.value
        assert forecast.hi - forecast.lo > answer.value.hi - answer.value.lo
    because = [s.text for s in explain_data(ledger, next(iter(ahead.values())).estimate_id).because]
    assert any("next week allows for that" in line for line in because)


def test_a_day_with_nothing_seen_yet_is_forecast_from_its_clicks(ledger):
    for d in range(9):
        ingest_day(ledger, d)
    quiet = pd.DataFrame(
        {
            "date": [day(8)] * 3,
            "campaign_id": ["q1", "q2", "q3"],
            "clicks": [100.0, 400.0, 0.0],
            "conversions": [0.0, 0.0, 0.0],
        }
    )
    engine.ingest_rows(
        ledger,
        quiet,
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=day(8),
        source_file="quiet.csv",
    )
    report = engine.run(ledger, as_of=day(8))
    today = {
        e.finding.subject.entity.key: e
        for e in report.estimates
        if e.analysis.name == "delay_forecast" and e.finding.commitment.target.date_from == day(8)
    }

    small, large = today["q1"], today["q2"]
    assert 0 < small.value.point < large.value.point
    assert 0 <= small.value.lo <= small.value.point <= small.value.hi
    assert small.finding.commitment.stratum == "age=0d,none_seen"
    assert small.finding.commitment.baselines["naive"] == 0
    assert "q3" not in today, "nothing seen and no clicks: nothing to forecast"
    text = explain_text(ledger, small.estimate_id)
    assert "No conversion has arrived yet" in text and "100 clicks" in text
    assert "cost per conversion" not in text, "the upload has no spend to speak of"


def _by_horizon(report: engine.RunReport) -> dict[int, list[engine.Estimate]]:
    out: dict[int, list[engine.Estimate]] = {}
    for e in report.estimates:
        if e.is_prediction and e.analysis.name == "delay_forecast":
            t = e.finding.commitment.target
            out.setdefault((t.resolves_on - t.date_from).days, []).append(e)
    return out


def test_an_early_and_a_30_day_forecast_run_by_default(ledger):
    for d in range(35):
        s = slow_campaign_export(d)
        engine.ingest_rows(
            ledger,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
        )
        if d == 20:
            early = engine.run(ledger, as_of=day(d))
    assert set(_by_horizon(early)) == {7}
    waiting = [u for c in early.capabilities for u in c.unmet if "30" in c.analysis.title]
    assert [u.code for u in waiting] == [engine.Reason.NEEDS_RESTATED_HISTORY]
    assert [engine.say.unmet(u)[0].text for u in waiting] == [
        "Needs the same dates uploaded again 30 or more days after delivery, "
        "holding 200+ conversions in all; the engine learns how late "
        "conversions arrive from what changed."
    ]

    both = _by_horizon(engine.run(ledger, as_of=day(34)))
    assert set(both) == {7, 30} and len(both[7]) == 7 and len(both[30]) == 30
    today = {
        h: next(e for e in es if e.finding.commitment.target.date_from == day(34))
        for h, es in both.items()
    }
    assert today[30].value.point > today[7].value.point, "a quarter is still to come after day 7"


def test_recommendations_need_non_overlapping_intervals(ledger):
    report = _run_days(ledger, range(8))
    by_id = {e.estimate_id: e for e in report.estimates}
    assert report.recommendations
    for rec in report.recommendations:
        best, second = (by_id[i] for i in rec.basis)
        assert best.value.lo > second.value.hi
        assert engine.Flag.THIN not in best.finding.flags | second.finding.flags
    rec = engine.decide(ledger, report.recommendations[0].recommendation_id, "approved")
    assert rec.recommendation.verdict == "approved"
    assert engine.run(ledger, as_of=day(7)).recommendations[0].verdict == "approved"


def test_a_campaign_total_sums_its_days_and_widens_for_days_that_miss_together(ledger):
    report = _run_days(ledger, range(20), **CONVERSIONS_ARRIVE_LATER_FROM_DAY_8)
    days = [e.finding for e in report.estimates if e.analysis.name == "delay_forecast"]
    totals = {(e.finding.subject.entity.key, e.finding.metric): e.finding for e in report.totals}
    assert [e.finding.subject.entity.key for e in report.totals][:2] == ["c1", "c1"], (
        "largest campaign first, its conversions then its cost per conversion"
    )

    c1 = totals[("c1", engine.Metric.CONVERSIONS)]
    mine = [f for f in days if f.subject.entity.key == "c1"]
    assert c1.value.point == pytest.approx(sum(f.value.point for f in mine))
    assert c1.commitment.baselines["naive"] == sum(f.commitment.baselines["naive"] for f in mine)
    assert c1.commitment.target.resolves_on == day(26)
    assert (c1.commitment.target.date_from, c1.commitment.target.date_to) == (day(13), day(19))

    independent = engine.run(
        ledger, as_of=day(19), analyses=(engine.CampaignTotal(together="independent"),)
    )
    alone = next(
        e.finding.value
        for e in independent.estimates
        if e.finding.subject.entity.key == "c1" and e.finding.metric is engine.Metric.CONVERSIONS
    )
    assert alone.point == pytest.approx(c1.value.point)
    assert c1.value.hi - c1.value.lo > 1.3 * (alone.hi - alone.lo), (
        "the default range allows for days that miss together"
    )

    cpa = totals[("c1", engine.Metric.CPA)]
    spend = 7 * 2 * CAMPAIGNS["c1"].clicks_per_device_per_day * 0.5
    assert cpa.value.point == pytest.approx(spend / c1.value.point)
    assert cpa.value.lo == pytest.approx(spend / c1.value.hi)
    assert cpa.commitment.baselines["naive"] == pytest.approx(
        spend / c1.commitment.baselines["naive"]
    )
    because = [
        s.text for s in explain_data(ledger, next(e.estimate_id for e in report.totals)).because
    ]
    assert any("miss in the same direction" in line for line in because)


def test_campaign_totals_are_scored_against_the_sum_of_their_days(ledger):
    _run_days(ledger, range(26))
    record = {
        r.stratum: r
        for r in engine.track_record(ledger, as_of=day(25))
        if r.analysis.name == "campaign_total"
    }
    assert set(record) == {"conversions,short_history", "cost_per_conversion,short_history"}, (
        "totals scored by day 25 were made by day 18, before 14 matured days existed"
    )
    assert all(r.n >= 4 * 5 for r in record.values())
    total = record["conversions,short_history"]
    assert total.actual_sum == pytest.approx(total.forecast_sum["raw"], rel=0.1)
    assert total.median_ape_raw < total.median_ape_baselines["naive"]


def test_cost_per_conversion_needs_spend_and_a_conversion_seen(ledger):
    for d in range(10):
        ingest_day(ledger, d)
    quiet = pd.DataFrame(
        {
            "date": [day(9)] * 2,
            "campaign_id": ["q1", "q2"],
            "clicks": [100.0, 100.0],
            "conversions": [0.0, 2.0],
        }
    )
    engine.ingest_rows(
        ledger,
        quiet,
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=day(9),
        source_file="quiet.csv",
    )
    metrics = {}
    for e in engine.run(ledger, as_of=day(9)).totals:
        metrics.setdefault(e.finding.subject.entity.key, set()).add(e.finding.metric)
    assert metrics["q1"] == metrics["q2"] == {engine.Metric.CONVERSIONS}, "no spend column"
    assert metrics["c1"] == {engine.Metric.CONVERSIONS, engine.Metric.CPA}


def test_an_empty_ledger_raises_the_typed_error_the_commands_still_report_as_a_value_error(ledger):
    with pytest.raises(engine.EmptyLedger, match="Nothing has been uploaded yet"):
        engine.latest_upload_day(ledger)
    assert issubclass(engine.EmptyLedger, ValueError)
