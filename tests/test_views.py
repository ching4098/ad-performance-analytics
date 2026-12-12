from __future__ import annotations

import json
from typing import get_args, get_type_hints

import pandas as pd
import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.contract import types as wire
from tests.synthetic import day, ingest_day

PARITY = [
    (wire.Flag, {f.value for f in engine.Flag}),
    (wire.Metric, {m.name.lower() for m in engine.Metric}),
    (wire.ReasonCode, {r.value for r in engine.Reason}),
    (wire.IssueCode, {c.value for c in engine.IssueCode}),
    (wire.Severity, {s.value for s in engine.Severity}),
    (wire.Level, set(get_args(engine.EntityLevel))),
    (wire.Call, set(get_args(get_type_hints(engine.Change)["call"]))),
    (wire.Verdict, set(get_args(get_type_hints(engine.Recommendation)["verdict"]))),
]


@pytest.mark.parametrize(("literal", "engine_values"), PARITY, ids=lambda p: str(p)[:30])
def test_every_wire_literal_lists_exactly_the_engines_values(literal, engine_values):
    assert set(get_args(literal)) == engine_values


def _cmd(*args: str) -> str:
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def _filled(settings, days: int = 10) -> None:
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(settings, Mode.read).con
    for d in range(days):
        ingest_day(ledger, d)
    ledger.close()


def test_explain_json_validates_and_its_headline_is_the_texts_first_line(settings):
    from adperf.ledger import Mode, open_ledger

    _filled(settings)
    ledger = open_ledger(settings, Mode.read).con
    est = engine.run(ledger, as_of=day(9)).totals[0]
    ledger.close()
    text = _cmd("explain", est.estimate_id)
    env = wire.Envelope[wire.ExplainPayload].model_validate_json(
        _cmd("explain", est.estimate_id, "--json")
    )
    assert env.contract == wire.CONTRACT_VERSION and env.command == "explain"
    assert env.data.headline.text == text.splitlines()[0]
    assert env.data.estimate_id == est.estimate_id


def _unsegmented_without_conversions(settings) -> None:
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(settings, Mode.read).con
    rows = [
        {
            "date": day(t),
            "campaign_id": c,
            "campaign_name": c.upper(),
            "clicks": 100.0,
            "impressions": 2000.0,
            "spend": 10.0,
        }
        for c in ("a", "b")
        for t in range(10)
    ]
    engine.ingest_rows(
        ledger,
        pd.DataFrame(rows),
        platform="generic",
        breakdown=engine.Breakdown(()),
        known_at=day(9),
        source_file="clicks_only.csv",
    )
    ledger.close()


def test_capabilities_json_has_one_row_per_analysis_and_scope_with_all_its_reasons(settings):
    _unsegmented_without_conversions(settings)
    env = wire.Envelope[wire.CapabilitiesPayload].model_validate_json(
        _cmd("capabilities", "--json")
    )
    scopes = [(r.analysis, r.scope) for r in env.data.capabilities]
    assert len(scopes) == len(set(scopes))
    waiting = [
        r.availability
        for r in env.data.capabilities
        if isinstance(r.availability, wire.Unavailable)
    ]
    assert waiting and all(len(a.reasons) >= 2 for a in waiting)
    text = _cmd("capabilities").splitlines()
    assert len(text) == len(env.data.capabilities) + sum(len(a.reasons) for a in waiting)
    for a in waiting:
        for reason in a.reasons:
            assert f"     {reason.say.text}" in text


def test_run_json_has_one_unavailable_group_per_analysis(settings):
    _unsegmented_without_conversions(settings)
    env = wire.Envelope[wire.RunPayload].model_validate_json(_cmd("run", "--json"))
    waiting = [g for g in env.data.groups if isinstance(g, wire.UnavailableGroup)]
    assert waiting and all(len(g.reasons) >= 2 for g in waiting)
    assert len({(g.analysis, g.title) for g in waiting}) == len(waiting)
    text = _cmd("run").splitlines()
    for g in waiting:
        assert text.count(f"  {g.title}: not available yet") == 1
        for reason in g.reasons:
            assert f"    {reason.say.text}" in text


def test_an_unavailable_number_must_carry_a_reason():
    with pytest.raises(ValueError):
        wire.Unavailable(state="unavailable", reasons=[])


def test_version_json_names_the_contract_and_every_analysis(settings):
    env = wire.Envelope[wire.VersionPayload].model_validate_json(_cmd("version", "--json"))
    assert env.data.contract == wire.CONTRACT_VERSION == "1.16.0"
    assert [a.name for a in env.data.analyses] == [a.key.name for a in engine.ANALYSES]
    assert json.loads(_cmd("version", "--json"))["data"]["engine"] == env.data.engine


def test_run_json_carries_every_total_and_the_first_show_of_each_group(settings):
    from adperf.ledger import Mode, open_ledger

    _filled(settings, 12)
    out = _cmd("run", "--as-of", day(11).isoformat(), "--show", "3", "--json")
    env = wire.Envelope[wire.RunPayload].model_validate_json(out)
    ledger = open_ledger(settings, Mode.read).con
    report = engine.run(ledger, as_of=day(11))
    ledger.close()
    assert [c.number.estimate_id for c in env.data.totals] == [e.estimate_id for e in report.totals]
    forecasts = [g for g in env.data.groups if isinstance(g, wire.AvailableGroup)]
    assert forecasts and all(len(g.claims) <= 3 <= g.count for g in forecasts)
    assert len(env.data.recommendations) == len(report.recommendations)


def test_two_accounts_sharing_a_campaign_key_are_separate_in_json_and_in_the_texts_grouping(
    settings,
):
    from adperf.ledger import Mode, open_ledger
    from tests.synthetic import day_exports

    ledger = open_ledger(settings, Mode.read).con
    for d in range(12):
        for account in ("acct-a", "acct-b"):
            for s in day_exports(d):
                engine.ingest_rows(
                    ledger,
                    s.frame.assign(account_id=account),
                    platform=s.platform,
                    breakdown=s.breakdown,
                    known_at=s.known_at,
                    source_file=f"{account}_{s.source_file}",
                )
    ledger.close()
    day_arg = ["--as-of", day(11).isoformat()]
    env = wire.Envelope[wire.RunPayload].model_validate_json(_cmd("run", *day_arg, "--json"))
    subjects = {(c.subject.account_key, c.subject.key) for c in env.data.totals}
    assert {a for a, _ in subjects} == {"acct-a", "acct-b"}
    assert len(subjects) == 8
    text = _cmd("run", *day_arg, "--show", "4")
    assert "... 4 more campaign(s)" in text
    assert len([c for c in env.data.totals if c.subject.key == "c1"]) >= 2


def test_run_text_and_json_agree_on_every_recommendation(settings):
    _filled(settings, 12)
    day_arg = ["--as-of", day(11).isoformat()]
    text = _cmd("run", *day_arg)
    env = wire.Envelope[wire.RunPayload].model_validate_json(_cmd("run", *day_arg, "--json"))
    for r in env.data.recommendations:
        assert f"  {r.recommendation_id}  {r.say.text}  [{r.verdict}]" in text


def test_brief_and_changes_json_validate_and_match_their_text(settings):
    _filled(settings, 28)
    day_arg = ["--as-of", day(27).isoformat()]
    _cmd("run", *day_arg)
    brief = wire.Envelope[wire.BriefPayload].model_validate_json(_cmd("brief", *day_arg, "--json"))
    text = _cmd("brief", *day_arg)
    for pick in brief.data.items:
        assert pick.say.text in text and pick.effect.say.text in text
    changes = wire.Envelope[wire.ChangesPayload].model_validate_json(
        _cmd("changes", *day_arg, "--json")
    )
    text = _cmd("changes", *day_arg, "--show", "100")
    assert changes.data.campaigns
    for change in changes.data.campaigns:
        assert f"  {change.estimate_id[:8]}  {change.headline.text}" in text
    assert [s.text for s in changes.data.summary[:2]] == text.splitlines()[:2]


@pytest.mark.parametrize(
    ("n", "share", "code"),
    [
        (10, 0.8, "too_few_to_judge"),
        (40, 0.8, "too_few_to_judge"),
        (1000, 0.8, "about_right"),
        (1000, 0.9, "too_wide"),
        (1000, 0.7, "too_narrow"),
    ],
)
def test_the_honesty_label_follows_the_wilson_interval(n, share, code):
    assert engine.say.honesty(n, engine.say.wilson(share, n), 0.8).code == code


def test_no_scored_forecast_is_the_whole_interval_and_too_few_to_judge():
    assert engine.say.wilson(0.0, 0) == (0.0, 1.0)
    assert engine.say.honesty(0, engine.say.wilson(0.0, 0), 0.8).code == "too_few_to_judge"


def test_a_ledger_with_no_scored_forecast_has_nothing_scored_in_both_tables(settings):
    _filled(settings, 3)
    out = _cmd("track-record", "--json")
    env = wire.Envelope[wire.TrackRecordPayload].model_validate_json(out)
    assert isinstance(env.data.by_made_at, wire.NothingScored)
    assert isinstance(env.data.by_size, wire.NothingScored)
    assert _cmd("track-record").strip() == env.data.by_made_at.say.text


def test_track_record_json_labels_every_row_and_its_text_is_the_table(settings):
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(settings, Mode.read).con
    for d in range(30):
        ingest_day(ledger, d)
        engine.run(ledger, as_of=day(d))
    ledger.close()
    env = wire.Envelope[wire.TrackRecordPayload].model_validate_json(_cmd("track-record", "--json"))
    assert isinstance(env.data.by_made_at, wire.Scored)
    rows = env.data.by_made_at.rows
    assert rows and all(r.label.code and r.say.text for r in rows)
    for r in rows:
        interval = (r.in_range.lo, r.in_range.hi)
        assert interval == engine.say.wilson(r.in_range.corrected, r.n)
        assert engine.say.honesty(r.n, interval, r.in_range.target).code == r.label.code
    text = _cmd("track-record")
    assert text.splitlines()[0].startswith("analysis")
    assert len(text.splitlines()) >= len(rows) + 1


def test_the_engine_commands_format_no_numbers_themselves():
    import ast
    from pathlib import Path

    engine_commands = {
        "capabilities_cmd",
        "run_cmd",
        "explain_cmd",
        "track_record_cmd",
        "brief_cmd",
        "changes_cmd",
        "version_cmd",
    }
    tree = ast.parse((Path(engine.__file__).parents[1] / "commands.py").read_text(encoding="utf-8"))
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name in engine_commands:
            assert not [n for n in ast.walk(fn) if isinstance(n, ast.JoinedStr)], fn.name


def test_track_record_text_names_the_honesty_label_beside_each_row(settings):
    from adperf.ledger import Mode, open_ledger
    from tests.synthetic import day, day_exports

    ledger = open_ledger(settings, Mode.read).con
    for d in range(17):
        for s in day_exports(d, late=2.0, late_from=8):
            engine.ingest_rows(
                ledger,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
        engine.run(ledger, as_of=day(d), analyses=(engine.DelayForecast(), engine.CampaignTotal()))
    ledger.close()
    env = wire.Envelope[wire.TrackRecordPayload].model_validate_json(_cmd("track-record", "--json"))
    assert isinstance(env.data.by_made_at, wire.Scored)
    lines = _cmd("track-record").splitlines()
    rows = [
        r
        for t in (env.data.by_made_at, env.data.by_size)
        if isinstance(t, wire.Scored)
        for r in t.rows
    ]
    labels = {r.label.code for r in rows}
    assert labels <= {"about_right", "too_wide", "too_narrow", "too_few_to_judge"}
    data_lines = [ln for ln in lines if "%" in ln and "median error" not in ln]
    assert len(data_lines) == len(rows)
    for line, row in zip(data_lines, rows, strict=True):
        assert line.endswith(row.label.code.replace("_", " "))
    assert all(ln.endswith("ranges") for ln in lines if "median error:" in ln)
