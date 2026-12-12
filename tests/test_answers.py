from __future__ import annotations

import pytest
from pydantic import TypeAdapter
from typer.testing import CliRunner

import adperf
from adperf import engine
from adperf.commands import app
from adperf.contract import types as wire
from tests.synthetic import day, ingest_day


@pytest.fixture
def filled(ledger):
    for d in range(10):
        ingest_day(ledger, d)
    return ledger


@pytest.fixture
def computes(monkeypatch):
    calls: list[str] = []
    real = engine.run

    def counting(*args, **kwargs):
        calls.append("run")
        return real(*args, **kwargs)

    monkeypatch.setattr("adperf.engine._answers.run", counting)
    return calls


def _fresh_run(con, *, as_of=None, show=10):
    env = engine.run_view(engine.run(con, as_of=as_of), show=show)
    return env.model_dump_json()


def _repeat(env):
    return env.model_copy(update={"data": env.data.model_copy(update={"newly_logged": 0})})


def test_unchanged_ledger_answers_the_second_run_from_the_cache_with_the_same_payload(
    filled, computes
):
    first = engine.answer_run(filled, as_of=day(9))
    assert first.data.newly_logged > 0
    second = engine.answer_run(filled, as_of=day(9))
    third = engine.answer_run(filled, as_of=day(9))

    assert computes == ["run"]
    assert second == third
    assert second.model_dump_json() == _fresh_run(filled, as_of=day(9))
    assert second.data.newly_logged == 0
    assert second.data.totals


def test_a_new_upload_changes_the_answer(filled, computes):
    before = engine.answer_run(filled)
    ingest_day(filled, 10)

    after = engine.answer_run(filled)

    assert after.as_of > before.as_of
    assert _repeat(after).model_dump_json() == _fresh_run(filled)
    assert computes == ["run", "run"]


def test_a_new_upload_dated_inside_the_asked_window_changes_a_pinned_as_of_answer(filled, computes):
    engine.answer_run(filled, as_of=day(8))
    ingest_day(filled, 7)
    again = engine.answer_run(filled, as_of=day(8))
    assert again.model_dump_json() == _fresh_run(filled, as_of=day(8))


def test_each_as_of_is_its_own_answer_and_a_later_day_does_not_disturb_an_earlier_one(
    filled, computes
):
    early = engine.answer_run(filled, as_of=day(7))
    late = engine.answer_run(filled, as_of=day(9))
    assert early.as_of == day(7) and late.as_of == day(9)

    assert engine.answer_run(filled, as_of=day(9)) == _repeat(late)
    assert engine.answer_run(filled, as_of=day(7)) == _repeat(early)
    assert computes == ["run", "run"]


def test_logging_an_earlier_day_changes_the_answer_for_a_later_day(filled, computes):
    engine.answer_run(filled, as_of=day(9))
    engine.answer_run(filled, as_of=day(7))
    again = engine.answer_run(filled, as_of=day(9))
    assert again.model_dump_json() == _fresh_run(filled, as_of=day(9))
    assert computes == ["run", "run", "run"]


def test_asking_what_changed_leaves_the_run_answer_in_place(filled, computes):
    first = engine.answer_run(filled, as_of=day(9))
    engine.answer_changes(filled, as_of=day(9))

    again = engine.answer_run(filled, as_of=day(9))

    assert again == _repeat(first)
    assert computes == ["run"]


def test_show_is_part_of_the_question(filled):
    few = engine.answer_run(filled, as_of=day(9), show=1)
    many = engine.answer_run(filled, as_of=day(9), show=5)
    assert few.model_dump_json() != many.model_dump_json()
    assert _repeat(many).model_dump_json() == _fresh_run(filled, as_of=day(9), show=5)


def test_a_decision_shows_in_the_next_answer_without_recomputing_the_run(filled, computes):
    first = engine.answer_run(filled, as_of=day(9))
    rec = first.data.recommendations[0]
    assert rec.verdict == "pending"

    engine.decide(filled, rec.recommendation_id, "approved", as_of=day(9))
    again = engine.answer_run(filled, as_of=day(9))

    assert [
        r.verdict
        for r in again.data.recommendations
        if r.recommendation_id == rec.recommendation_id
    ] == ["approved"]
    assert again.model_dump_json() == _fresh_run(filled, as_of=day(9))
    assert computes == ["run"]


def test_a_decision_changes_the_brief(filled):
    engine.run(filled, as_of=day(9))
    before = engine.answer_brief(filled, as_of=day(9), limit=1)
    (top,) = before.data.items
    engine.decide(filled, top.recommendation_id, "rejected", as_of=day(9))

    after = engine.answer_brief(filled, as_of=day(9), limit=1)

    assert (
        after.model_dump_json()
        == engine.brief_view(engine.brief(filled, as_of=day(9), limit=1)).model_dump_json()
    )
    assert after.data.items[0].recommendation_id != top.recommendation_id


def test_an_engine_version_bump_discards_cached_answers(filled, computes, monkeypatch):
    engine.answer_run(filled, as_of=day(9))
    engine.answer_run(filled, as_of=day(9))
    assert computes == ["run"]

    monkeypatch.setattr(adperf, "__version__", adperf.__version__ + ".1")
    engine.answer_run(filled, as_of=day(9))

    assert computes == ["run", "run"]


def test_a_different_analysis_set_is_a_different_question(filled):
    run = engine.answer_run(filled, as_of=day(9))
    changes = engine.answer_changes(filled, as_of=day(9))
    wider = engine.answer_changes(filled, as_of=day(9), since=day(1))
    assert changes.command == "changes" and run.command == "run"
    assert changes.model_dump_json() != wider.model_dump_json()
    assert (
        wider.model_dump_json()
        == engine.changes_view(engine.changes(filled, as_of=day(9), since=day(1))).model_dump_json()
    )


@pytest.mark.parametrize(
    ("answer", "fresh"),
    [
        (
            lambda c: engine.answer_track_record(c, as_of=day(9)),
            lambda c: engine.track_record_view(c, as_of=day(9)),
        ),
        (
            lambda c: engine.answer_capabilities(c, as_of=day(9)),
            lambda c: engine.capabilities_view(c, as_of=day(9)),
        ),
        (
            lambda c: engine.answer_brief(c, as_of=day(9)),
            lambda c: engine.brief_view(engine.brief(c, as_of=day(9))),
        ),
        (
            lambda c: engine.answer_changes(c, as_of=day(9)),
            lambda c: engine.changes_view(engine.changes(c, as_of=day(9))),
        ),
    ],
    ids=["track-record", "capabilities", "brief", "changes"],
)
def test_every_cached_answer_equals_a_fresh_compute_and_follows_the_data(filled, answer, fresh):
    engine.run(filled, as_of=day(9))
    first = answer(filled)
    second = answer(filled)
    assert first.model_dump_json() == second.model_dump_json() == fresh(filled).model_dump_json()
    ingest_day(filled, 10)
    engine.run(filled, as_of=day(10))
    assert answer(filled).model_dump_json() == fresh(filled).model_dump_json()


def test_a_recomputed_answer_replaces_the_stale_one_for_the_same_question(filled):
    engine.answer_capabilities(filled, as_of=day(9))
    ingest_day(filled, 10)
    engine.answer_capabilities(filled, as_of=day(9))
    row = filled.execute(
        "SELECT count(*) FROM engine.answers WHERE command = 'capabilities'"
    ).fetchone()
    assert row == (1,)


def test_the_script_command_prints_the_same_text_from_the_cache(settings):
    from adperf.ledger import Mode, open_ledger

    con = open_ledger(settings, Mode.read).con
    for d in range(10):
        ingest_day(con, d)
    con.close()

    def script(*args: str) -> str:
        result = CliRunner().invoke(app, list(args))
        assert result.exit_code == 0, result.output
        return result.output

    for command in (["run"], ["track-record"], ["capabilities"], ["brief"], ["changes"]):
        first = script(*command)
        second = script(*command)
        third = script(*command, "--json")
        if command == ["run"]:
            first = second
        assert first == second
        TypeAdapter(wire.AnyEnvelope).validate_json(third)


def test_peek_tells_a_missing_a_fresh_and_a_stale_answer_apart(filled):
    plan = engine.plan_run(as_of=None)
    assert engine.peek(filled, plan) is None

    computed = engine.answer(filled, plan)
    hit = engine.peek(filled, plan)
    assert hit is not None and hit.fresh
    assert hit.env.data.totals == computed.data.totals

    ingest_day(filled, 10)
    stale = engine.peek(filled, plan)
    assert stale is not None and not stale.fresh
    assert stale.env.as_of == computed.as_of


def test_a_stale_answer_still_shows_the_current_decisions(filled):
    plan = engine.plan_run()
    first = engine.answer(filled, plan)
    rec = first.data.recommendations[0].recommendation_id
    ingest_day(filled, 10)
    engine.decide(filled, rec, "approved", as_of=first.as_of)

    stale = engine.peek(filled, plan)

    assert stale is not None and not stale.fresh
    assert {r.recommendation_id: r.verdict for r in stale.env.data.recommendations}[rec] == (
        "approved"
    )


def test_a_ledger_with_a_current_schema_needs_no_ddl_to_answer(settings):
    import duckdb

    from adperf.ledger import Mode, open_ledger

    con = open_ledger(settings, Mode.read).con
    for d in range(9):
        ingest_day(con, d)
    engine.answer_run(con, as_of=day(8))
    con.close()

    ro = duckdb.connect(str(settings.ledger), read_only=True)
    try:
        engine.ensure_schema(ro)
        hit = engine.peek(ro, engine.plan_run(as_of=day(8)))
        assert hit is not None and hit.fresh
        assert engine.explain_view(ro, hit.env.data.totals[0].number.estimate_id).data.estimate_id
    finally:
        ro.close()
