from __future__ import annotations

import os
from dataclasses import replace

from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.ledger import connect_ledger
from tests.conftest import FIXTURES
from tests.synthetic import CAMPAIGNS, IMPRESSIONS_PER_CLICK, day, day_exports

MEASURES = ["clicks", "impressions", "spend", "conversions"]
C4_VOLUME_MULTIPLIER = 3
C4_WEEKLY_DESKTOP_IMPRESSIONS = (
    CAMPAIGNS["c4"].clicks_per_device_per_day
    * C4_VOLUME_MULTIPLIER
    * IMPRESSIONS_PER_CLICK["desktop"]
    * 7
)
CLICK_RATE_GAP_MOBILE_OVER_DESKTOP = (
    1 / IMPRESSIONS_PER_CLICK["mobile"] - 1 / IMPRESSIONS_PER_CLICK["desktop"]
)
C4_WEEKLY_GAIN = C4_WEEKLY_DESKTOP_IMPRESSIONS * CLICK_RATE_GAP_MOBILE_OVER_DESKTOP


def _ingest(ledger, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            frame = s.frame.copy()
            frame.loc[frame["campaign_id"] == "c4", MEASURES] *= C4_VOLUME_MULTIPLIER
            engine.ingest_rows(
                ledger,
                frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


def _campaign(p: engine.Pick) -> str:
    return p.favoured.finding.subject.entity.key


def test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(ledger):
    _ingest(ledger, range(9))
    report = engine.run(ledger, as_of=day(8))
    assert len(report.recommendations) == 4

    b = engine.brief(ledger, as_of=day(8), limit=2)

    assert [_campaign(p) for p in b.items] == ["c4", "c1"]
    assert b.held_back == 2
    assert all(p.favoured.finding.subject.segment.values == ("mobile",) for p in b.items)
    assert abs(b.items[0].effect / C4_WEEKLY_GAIN - 1) < 0.1
    assert engine.brief(ledger, as_of=day(8)).held_back == 0


def test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(ledger):
    _ingest(ledger, range(23))
    engine.run(ledger, as_of=day(8))
    top = engine.brief(ledger, as_of=day(8), limit=1).items[0]
    engine.decide(ledger, top.recommendation.recommendation_id, "approved", as_of=day(8))

    engine.run(ledger, as_of=day(9))
    assert "c4" not in {_campaign(p) for p in engine.brief(ledger, as_of=day(9)).items}
    (pending,) = engine.follow_ups(ledger, as_of=day(9))
    assert not pending.resolved

    approved_week_is_known = day(15)
    engine.run(ledger, as_of=approved_week_is_known)
    (up,) = engine.brief(ledger, as_of=approved_week_is_known).follow_ups
    assert up.pick.recommendation == top.recommendation
    assert abs(up.effect_actual / C4_WEEKLY_GAIN - 1) < 0.02


def test_of_two_held_follow_ups_resolving_together_the_larger_effect_is_first(ledger):
    _ingest(ledger, range(23))
    engine.run(ledger, as_of=day(8))
    for pick in engine.brief(ledger, as_of=day(8), limit=2).items:
        engine.decide(ledger, pick.recommendation.recommendation_id, "approved", as_of=day(8))

    engine.run(ledger, as_of=day(15))
    ups = engine.brief(ledger, as_of=day(15)).follow_ups

    assert len(ups) == 2
    assert len({u.pick.resolves_on for u in ups}) == 1
    assert all((u.effect_actual or 0) > 0 for u in ups)
    assert [_campaign(u.pick) for u in ups] == ["c4", "c1"]


def test_rejected_advice_is_not_shown_again(ledger):
    _ingest(ledger, range(10))
    engine.run(ledger, as_of=day(8))
    top = engine.brief(ledger, as_of=day(8), limit=1).items[0]
    engine.decide(ledger, top.recommendation.recommendation_id, "rejected", as_of=day(8))
    engine.run(ledger, as_of=day(9))
    b = engine.brief(ledger, as_of=day(9))
    assert "c4" not in {_campaign(p) for p in b.items}
    assert not b.follow_ups


PointLoHi = tuple[float, float, float]


def _with_next_week_forecasts_and_volume(
    p: engine.Pick,
    favoured: PointLoHi,
    other: PointLoHi,
    volume: float,
) -> engine.Pick:
    def forecast(e: engine.Estimate, v: PointLoHi) -> engine.Estimate:
        return replace(e, value=replace(e.value, point=v[0], lo=v[1], hi=v[2]))

    return replace(
        p, favoured=forecast(p.favoured, favoured), other=forecast(p.other, other), volume=volume
    )


def test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(ledger):
    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    real = engine.brief(ledger, as_of=day(8)).items[0]
    likely = _with_next_week_forecasts_and_volume(
        real, (0.030, 0.026, 0.034), (0.026, 0.022, 0.030), volume=100_000
    )
    unlikely = _with_next_week_forecasts_and_volume(
        real, (0.030, 0.010, 0.050), (0.026, 0.006, 0.046), volume=10
    )
    assert likely.effect_range[0] < unlikely.effect_range[0] < 0, (
        "neither range clears zero; the large pick's low end is lower only for its volume"
    )
    assert likely.confidence > unlikely.confidence
    assert max([unlikely, likely], key=lambda p: p.rank_key) is likely


GOLDEN = FIXTURES / "golden_brief.txt"


def test_brief_cli_golden(settings):
    ledger = connect_ledger(settings=settings)
    day_the_approved_week_is_scored = 15
    _ingest(ledger, range(day_the_approved_week_is_scored + 1))
    ledger.close()
    runner = CliRunner()

    def cli(*args: str) -> str:
        result = runner.invoke(app, list(args))
        assert result.exit_code == 0, result.output
        return result.output

    cli("run", "--as-of", day(8).isoformat())
    first = cli("brief", "--limit", "2")
    for line in first.splitlines():
        if line.strip().startswith("id "):
            cli("recommend", "approve", line.split()[1])
    cli("run")
    two_follow_ups_capped_to_one = cli("brief", "--limit", "1")
    text = first + two_follow_ups_capped_to_one
    if os.environ.get("ADPERF_REGOLD"):
        GOLDEN.write_text(text, encoding="utf-8")
    assert text == GOLDEN.read_text(encoding="utf-8")


def test_picks_from_only_the_ranked_estimates_equal_picks_from_every_estimate(ledger):
    from adperf.engine import _brief, _ledger, _run

    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    every = _ledger.current_estimates(ledger, day(8))
    ranked = _ledger.current_estimates(ledger, day(8), ranked_only=True)
    assert 0 < len(ranked) < len(every)
    expected = _brief.picks(every, _run.recommend(every))
    assert expected
    assert _brief.picks(ranked, _run.recommend(ranked)) == expected
    assert _brief._picks_on(ledger, day(8)) == expected
