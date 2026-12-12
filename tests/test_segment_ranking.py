from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import NamedTuple

import pandas as pd
import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.config import get_settings
from adperf.ledger import Mode, open_ledger
from tests.conftest import explain_data
from tests.synthetic import CAMPAIGNS, EPOCH, day, day_exports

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
    ledger = open_ledger(settings, Mode.read).con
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
    other = open_ledger(get_settings(), Mode.read, path=tmp_path / "noisy.duckdb").con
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
    other = open_ledger(get_settings(), Mode.read, path=tmp_path / "noisy.duckdb").con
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


REGION = engine.Breakdown(("region",))


def _campaign_upload(
    ledger,
    key: str,
    breakdown: engine.Breakdown,
    *,
    name: str | None,
    known_at,
    source: str,
    platform: str = "generic",
    account: str | None = None,
) -> None:
    segments = {engine.TOTAL: [None], DEVICE: ["mobile", "desktop"], REGION: ["north"]}
    rows = [
        {
            "date": EPOCH + timedelta(days=t),
            "campaign_id": key,
            **({"campaign_name": name} if name else {}),
            **({"account_id": account} if account else {}),
            **({breakdown.dims[0]: seg} if seg else {}),
            "clicks": 100.0,
            "spend": 10.0,
            "conversions": 2.0 + (t % 2) * (seg == "desktop"),
            "impressions": 2000.0,
        }
        for seg in segments[breakdown]
        for t in range(28)
    ]
    engine.ingest_rows(
        ledger,
        pd.DataFrame(rows),
        platform=platform,
        breakdown=breakdown,
        known_at=known_at,
        source_file=source,
    )


def _unnamed_campaign(ledger, key: str, **kw) -> None:
    for breakdown in (engine.TOTAL, DEVICE):
        _campaign_upload(
            ledger,
            key,
            breakdown,
            name=None,
            known_at=LAST,
            source=f"{kw.get('platform', 'generic')}_{kw.get('account')}_{key}_{breakdown.key}.csv",
            **kw,
        )


def _name_it(
    ledger, key: str, name: str, *, known_at=LAST, source: str = "names.csv", **kw
) -> None:
    _campaign_upload(ledger, key, REGION, name=name, known_at=known_at, source=source, **kw)


def _shown_names(ledger, as_of) -> dict[tuple[str, str, str], set[str]]:
    report = engine.run(ledger, as_of=as_of)
    shown: dict[tuple[str, str, str], set[str]] = {}
    for e in report.estimates:
        subject = e.finding.subject
        if subject.entity.level != "campaign" or subject.segment.breakdown == REGION:
            continue
        entity = subject.entity
        shown.setdefault((entity.platform, entity.account_key, entity.key), set()).add(
            entity.label()
        )
    return shown


def test_a_name_first_uploaded_after_the_as_of_date_is_not_shown_before_that_date(ledger):
    _unnamed_campaign(ledger, "big")
    _name_it(ledger, "big", "Big later", known_at=LAST + timedelta(days=3))
    assert _shown_names(ledger, LAST + timedelta(days=2)) == {("generic", "", "big"): {"big"}}
    assert _shown_names(ledger, LAST + timedelta(days=3)) == {("generic", "", "big"): {"Big later"}}


def test_the_same_campaign_key_under_another_account_never_lends_a_name(ledger):
    for account in ("acct-a", "acct-b", "acct-c"):
        _unnamed_campaign(ledger, "big", account=account)
    _name_it(ledger, "big", "Big A", account="acct-a", source="names_a.csv")
    _name_it(ledger, "big", "Big B", account="acct-b", source="names_b.csv")
    assert _shown_names(ledger, LAST) == {
        ("generic", "acct-a", "big"): {"Big A"},
        ("generic", "acct-b", "big"): {"Big B"},
        ("generic", "acct-c", "big"): {"big"},
    }


def test_the_same_campaign_key_on_another_platform_never_lends_a_name(ledger):
    for platform in ("google", "meta", "tiktok"):
        _unnamed_campaign(ledger, "big", platform=platform)
    _name_it(ledger, "big", "Big Google", platform="google", source="names_google.csv")
    _name_it(ledger, "big", "Big Meta", platform="meta", source="names_meta.csv")
    assert _shown_names(ledger, LAST) == {
        ("google", "", "big"): {"Big Google"},
        ("meta", "", "big"): {"Big Meta"},
        ("tiktok", "", "big"): {"big"},
    }


def test_with_equal_known_at_the_later_load_gives_the_name(ledger):
    _unnamed_campaign(ledger, "big")
    _name_it(ledger, "big", "Alpha first", source="first.csv")
    _name_it(ledger, "big", "Zed second", source="second.csv")
    assert _shown_names(ledger, LAST) == {("generic", "", "big"): {"Zed second"}}


def test_with_equal_known_at_and_load_time_the_alphabetical_first_name_wins(ledger):
    _unnamed_campaign(ledger, "big")
    _name_it(ledger, "big", "Zed", source="first.csv")
    _name_it(ledger, "big", "Alpha", source="second.csv")
    ledger.execute("UPDATE raw.upload_delivery SET _loaded_at = TIMESTAMP '2026-01-01 00:00:00'")
    assert _shown_names(ledger, LAST) == {("generic", "", "big"): {"Alpha"}}


def test_a_campaign_total_and_a_change_show_the_borrowed_name(ledger):
    for d in range(21):
        for s in day_exports(d):
            engine.ingest_rows(
                ledger,
                s.frame.drop(columns="campaign_name"),
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
    names = pd.DataFrame(
        [
            {
                "date": day(t),
                "campaign_id": c,
                "campaign_name": f"Name of {c}",
                "region": "north",
                "clicks": 1.0,
            }
            for c in CAMPAIGNS
            for t in range(21)
        ]
    )
    engine.ingest_rows(
        ledger,
        names,
        platform="generic",
        breakdown=REGION,
        known_at=day(20),
        source_file="names.csv",
    )
    wanted = {f"Name of {c}" for c in CAMPAIGNS}
    run = engine.answer_run(ledger, as_of=day(20))
    assert {c.subject.name for c in run.data.totals} == wanted
    changes = engine.answer_changes(ledger, as_of=day(20))
    assert {c.subject.name for c in changes.data.campaigns} == wanted
