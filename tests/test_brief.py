"""The brief: ranked, capped recommendations, and the follow-up of approved ones.

Synthetic campaigns where mobile's click rate (5%) beats desktop's (3.3%) in every campaign,
so every campaign gets the same advice. Campaign c4 delivers three times its usual volume,
so moving its desktop impressions gains the most.
"""

from __future__ import annotations

import os
from dataclasses import replace

from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.warehouse import connect
from tests.conftest import FIXTURES
from tests.synthetic import day, day_exports

MEASURES = ["clicks", "impressions", "spend", "conversions"]
#: c4's desktop impressions in a week (700 clicks x 3 x 30 impressions per click x 7 days)
#: times the click-rate gap (1/20 - 1/30): the clicks moving them to mobile would gain
C4_WEEKLY_GAIN = 700 * 3 * 30 * 7 * (1 / 20 - 1 / 30)


def _ingest(con, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            frame = s.frame.copy()
            frame.loc[frame["campaign_id"] == "c4", MEASURES] *= 3
            engine.ingest_rows(
                con,
                frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


def _campaign(p: engine.Pick) -> str:
    return p.favoured.finding.subject.entity.key


def test_brief_puts_the_largest_sure_gain_first_and_counts_the_rest(con):
    _ingest(con, range(9))
    report = engine.run(con, as_of=day(8))
    assert len(report.recommendations) == 4

    b = engine.brief(con, as_of=day(8), limit=2)

    assert [_campaign(p) for p in b.items] == ["c4", "c1"]
    assert b.held_back == 2
    assert all(p.favoured.finding.subject.segment.values == ("mobile",) for p in b.items)
    assert abs(b.items[0].effect / C4_WEEKLY_GAIN - 1) < 0.1
    assert engine.brief(con, as_of=day(8)).held_back == 0


def test_approved_advice_leaves_the_brief_and_is_scored_once_its_week_is_known(con):
    _ingest(con, range(23))
    engine.run(con, as_of=day(8))
    top = engine.brief(con, as_of=day(8), limit=1).items[0]
    engine.decide(con, top.recommendation.recommendation_id, "approved", as_of=day(8))

    engine.run(con, as_of=day(9))
    assert "c4" not in {_campaign(p) for p in engine.brief(con, as_of=day(9)).items}
    (pending,) = engine.follow_ups(con, as_of=day(9))
    assert not pending.resolved

    engine.run(con, as_of=day(15))  # the week of 9 to 15 Jan is known: clicks do not wait
    (up,) = engine.brief(con, as_of=day(15)).follow_ups
    assert up.pick.recommendation == top.recommendation
    assert abs(up.effect_actual / C4_WEEKLY_GAIN - 1) < 0.02


def test_rejected_advice_is_not_shown_again(con):
    _ingest(con, range(10))
    engine.run(con, as_of=day(8))
    top = engine.brief(con, as_of=day(8), limit=1).items[0]
    engine.decide(con, top.recommendation.recommendation_id, "rejected", as_of=day(8))
    engine.run(con, as_of=day(9))
    b = engine.brief(con, as_of=day(9))
    assert "c4" not in {_campaign(p) for p in b.items}
    assert not b.follow_ups


def _reshaped(
    p: engine.Pick,
    favoured: tuple[float, float, float],
    other: tuple[float, float, float],
    volume: float,
) -> engine.Pick:
    """`p` with other next-week forecasts (point, lo, hi) and volume."""

    def forecast(e: engine.Estimate, v: tuple[float, float, float]) -> engine.Estimate:
        return replace(e, value=replace(e.value, point=v[0], lo=v[1], hi=v[2]))

    return replace(
        p, favoured=forecast(p.favoured, favoured), other=forecast(p.other, other), volume=volume
    )


def test_when_no_gain_is_sure_the_surest_pick_comes_first_not_the_smallest(con):
    _ingest(con, range(9))
    engine.run(con, as_of=day(8))
    real = engine.brief(con, as_of=day(8)).items[0]
    # Neither range clears zero. The large pick is the likelier to hold (z 1.0 against
    # 0.2), but the low end of its gain is far below zero only because its volume is large.
    likely = _reshaped(real, (0.030, 0.026, 0.034), (0.026, 0.022, 0.030), volume=100_000)
    unlikely = _reshaped(real, (0.030, 0.010, 0.050), (0.026, 0.006, 0.046), volume=10)
    assert likely.effect_range[0] < unlikely.effect_range[0] < 0
    assert likely.confidence > unlikely.confidence
    assert max([unlikely, likely], key=lambda p: p.rank_key) is likely


GOLDEN = FIXTURES / "golden_brief.txt"


def test_brief_cli_golden(settings):
    """Golden text. Regenerate with ADPERF_REGOLD=1 after a deliberate wording change."""
    con = connect(settings=settings)
    _ingest(con, range(16))  # the approved week, 10 to 16 Jan, is scored on the 16th
    con.close()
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
    # two follow-ups and a limit of one: a count, then one follow-up
    text = first + cli("brief", "--limit", "1")
    if os.environ.get("ADPERF_REGOLD"):
        GOLDEN.write_text(text, encoding="utf-8")
    assert text == GOLDEN.read_text(encoding="utf-8")
