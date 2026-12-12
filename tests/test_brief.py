from __future__ import annotations

import os
from dataclasses import replace

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.ledger import Mode, open_ledger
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


def _ids(picks) -> list[str]:
    return [p.recommendation.recommendation_id for p in picks]


def _decided(ledger, as_of=day(8)) -> list[tuple[str, str]]:
    b = engine.brief(ledger, as_of=as_of, limit=2)
    return [(p.recommendation.recommendation_id, p.recommendation.verdict) for p in b.decided]


def test_the_brief_lists_its_decided_picks_newest_first_and_undo_returns_one(ledger):
    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    first, second = _ids(engine.brief(ledger, as_of=day(8), limit=2).items)
    engine.decide(ledger, first, "approved", as_of=day(8))
    engine.decide(ledger, second, "rejected", as_of=day(8))

    b = engine.brief(ledger, as_of=day(8), limit=2)

    assert _decided(ledger) == [(second, "rejected"), (first, "approved")]
    assert not {first, second} & set(_ids(b.items))

    undone = engine.decide(ledger, first, "pending", as_of=day(8))

    assert undone.recommendation.verdict == "pending"
    after = engine.brief(ledger, as_of=day(8), limit=2)
    assert first in _ids(after.items)
    assert _ids(after.decided) == [second]
    assert not engine.follow_ups(ledger, as_of=day(8))


def test_undoing_a_pick_nobody_decided_leaves_it_pending(ledger):
    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    top = engine.brief(ledger, as_of=day(8), limit=1).items[0]

    rec = engine.decide(ledger, top.recommendation.recommendation_id, "pending", as_of=day(8))

    assert rec.recommendation.verdict == "pending"
    assert rec.outcome == "already_recorded"
    assert engine.brief(ledger, as_of=day(8), limit=1).items == (top,)


def test_a_repeat_verdict_is_already_recorded_and_writes_nothing(ledger):
    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    rid = _ids(engine.brief(ledger, as_of=day(8), limit=1).items)[0]
    first = engine.decide(ledger, rid, "approved", as_of=day(8), note="first note")
    assert first.outcome == "recorded"
    stored = ledger.execute("SELECT * FROM engine.decisions").fetchall()

    again = engine.decide(ledger, rid, "approved", as_of=day(8), note="a different note")

    assert again.outcome == "already_recorded"
    assert again.recommendation.verdict == "approved"
    assert ledger.execute("SELECT * FROM engine.decisions").fetchall() == stored


def test_a_verdict_changes_only_through_an_undo_and_that_makes_it_the_newest_decision(ledger):
    _ingest(ledger, range(9))
    engine.run(ledger, as_of=day(8))
    a, b = _ids(engine.brief(ledger, as_of=day(8), limit=2).items)
    engine.decide(ledger, a, "approved", as_of=day(8))
    engine.decide(ledger, b, "approved", as_of=day(8))
    with pytest.raises(Refusal, match="already approved") as refused:
        engine.decide(ledger, a, "rejected", as_of=day(8))
    assert refused.value.code is Code.already_decided
    assert _decided(ledger) == [(b, "approved"), (a, "approved")]

    engine.decide(ledger, a, "pending", as_of=day(8))
    engine.decide(ledger, a, "rejected", as_of=day(8))
    assert _decided(ledger) == [(a, "rejected"), (b, "approved")]
    engine.decide(ledger, b, "approved", as_of=day(8))
    assert _decided(ledger) == [(a, "rejected"), (b, "approved")]

    for verdict in ("approved", "rejected", "approved", "rejected"):
        for rid in (b, a):
            engine.decide(ledger, rid, "pending", as_of=day(8))
            engine.decide(ledger, rid, verdict, as_of=day(8))
            assert _decided(ledger)[0] == (rid, verdict)


def test_a_decision_belongs_to_its_advice_day_so_an_earlier_brief_never_shows_it(ledger):
    _ingest(ledger, range(10))
    engine.run(ledger, as_of=day(8))
    engine.run(ledger, as_of=day(9))
    (on_8,) = _ids(engine.brief(ledger, as_of=day(8), limit=1).items)
    (on_9,) = _ids(engine.brief(ledger, as_of=day(9), limit=1).items)
    with pytest.raises(ValueError, match="no single recommendation"):
        engine.decide(ledger, on_8, "approved", as_of=day(9))

    engine.decide(ledger, on_9, "approved", as_of=day(9))
    engine.decide(ledger, on_8, "approved", as_of=day(8))

    assert on_8 != on_9
    assert _ids(engine.brief(ledger, as_of=day(8)).decided) == [on_8]
    assert _ids(engine.brief(ledger, as_of=day(9)).decided) == [on_9]
    assert _ids(u.pick for u in engine.follow_ups(ledger, as_of=day(8))) == [on_8]


def test_undo_means_the_decision_never_happened_so_its_follow_up_and_note_go(ledger):
    _ingest(ledger, range(23))
    engine.run(ledger, as_of=day(8))
    kept, undone = _ids(engine.brief(ledger, as_of=day(8), limit=2).items)
    for rid in (kept, undone):
        engine.decide(ledger, rid, "approved", as_of=day(8), note="try it for a week")
    engine.run(ledger, as_of=day(15))
    assert {_ids([u.pick])[0] for u in engine.follow_ups(ledger, as_of=day(15)) if u.resolved} == {
        kept,
        undone,
    }

    engine.decide(ledger, undone, "pending", as_of=day(8))

    assert _ids(u.pick for u in engine.follow_ups(ledger, as_of=day(15))) == [kept]
    assert _ids(u.pick for u in engine.brief(ledger, as_of=day(15)).follow_ups) == [kept]
    notes = dict(ledger.execute("SELECT recommendation_id, note FROM engine.decisions").fetchall())
    assert notes == {kept: "try it for a week"}


def test_recommend_undo_puts_an_approved_recommendation_back_to_pending(settings):
    ledger = open_ledger(settings, Mode.read).con
    _ingest(ledger, range(9))
    ledger.close()
    runner = CliRunner()
    assert runner.invoke(app, ["run", "--as-of", day(8).isoformat()]).exit_code == 0
    brief = runner.invoke(app, ["brief", "--limit", "1"]).output
    rid = next(line.split()[1] for line in brief.splitlines() if line.strip().startswith("id "))

    approved = runner.invoke(app, ["recommend", "approve", rid])
    undone = runner.invoke(app, ["recommend", "undo", rid])

    assert approved.exit_code == 0 and approved.output.rstrip().endswith("[approved]")
    assert undone.exit_code == 0 and undone.output.rstrip().endswith("[pending]")
    assert rid in runner.invoke(app, ["brief", "--limit", "1"]).output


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


def test_brief_script_golden(settings):
    ledger = open_ledger(settings, Mode.read).con
    day_the_approved_week_is_scored = 15
    _ingest(ledger, range(day_the_approved_week_is_scored + 1))
    ledger.close()
    runner = CliRunner()

    def script(*args: str) -> str:
        result = runner.invoke(app, list(args))
        assert result.exit_code == 0, result.output
        return result.output

    script("run", "--as-of", day(8).isoformat())
    first = script("brief", "--limit", "2")
    for line in first.splitlines():
        if line.strip().startswith("id "):
            script("recommend", "approve", line.split()[1])
    script("run")
    two_follow_ups_capped_to_one = script("brief", "--limit", "1")
    text = first + two_follow_ups_capped_to_one
    if os.environ.get("ADPERF_REGOLD"):
        GOLDEN.write_text(text, encoding="utf-8")
    assert text == GOLDEN.read_text(encoding="utf-8")


def test_the_brief_covers_every_recommendation_the_run_made(ledger):
    _ingest(ledger, range(9))
    report = engine.run(ledger, as_of=day(8))
    brief = engine.brief(ledger, as_of=day(8), limit=100)
    assert report.recommendations
    assert brief.held_back == 0
    assert {p.recommendation.recommendation_id for p in brief.items} == {
        r.recommendation_id for r in report.recommendations
    }
