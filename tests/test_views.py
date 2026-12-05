from __future__ import annotations

import json
from typing import get_args, get_type_hints

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.cli import app
from adperf.contract import types as wire
from adperf.engine import _changes
from adperf.engine._types import EntityLevel
from tests.synthetic import day, ingest_day

PARITY = [
    (wire.Flag, {f.value for f in engine.Flag}),
    (wire.Metric, {m.name.lower() for m in engine.Metric}),
    (wire.ReasonCode, {r.value for r in engine.Reason}),
    (wire.IssueCode, {c.value for c in engine.IssueCode}),
    (wire.Severity, {s.value for s in engine.Severity}),
    (wire.Level, set(get_args(EntityLevel))),
    (wire.Call, set(get_args(_changes.Call))),
    (wire.Verdict, set(get_args(get_type_hints(engine.Recommendation)["verdict"]))),
]


@pytest.mark.parametrize(("literal", "engine_values"), PARITY, ids=lambda p: str(p)[:30])
def test_every_wire_literal_lists_exactly_the_engines_values(literal, engine_values):
    assert set(get_args(literal)) == engine_values


def _cli(*args: str) -> str:
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def _filled(settings, days: int = 10) -> None:
    from adperf.warehouse import connect

    con = connect(settings=settings)
    for d in range(days):
        ingest_day(con, d)
    con.close()


def test_explain_json_validates_and_its_headline_is_the_texts_first_line(settings):
    from adperf.warehouse import connect

    _filled(settings)
    con = connect(settings=settings)
    est = engine.run(con, as_of=day(9)).totals[0]
    con.close()
    text = _cli("explain", est.estimate_id)
    env = wire.Envelope[wire.ExplainPayload].model_validate_json(
        _cli("explain", est.estimate_id, "--json")
    )
    assert env.contract == wire.CONTRACT_VERSION and env.command == "explain"
    assert env.data.headline.text == text.splitlines()[0]
    assert env.data.estimate_id == est.estimate_id


def test_capabilities_json_has_a_row_per_unmet_reason_and_the_text_prints_each_once(settings):
    _filled(settings)
    out = _cli("capabilities", "--json")
    env = wire.Envelope[wire.CapabilitiesPayload].model_validate_json(out)
    waiting = [r for r in env.data.capabilities if isinstance(r.availability, wire.Unavailable)]
    assert waiting
    text = _cli("capabilities")
    for row in waiting:
        assert row.availability.say.text in text
    heads = {(r.title, r.scope.breakdown) for r in env.data.capabilities}
    assert len(text.splitlines()) == len(heads) + len(waiting)


def test_version_json_names_the_contract_and_every_analysis(settings):
    env = wire.Envelope[wire.VersionPayload].model_validate_json(_cli("version", "--json"))
    assert env.data.contract == wire.CONTRACT_VERSION
    assert [a.name for a in env.data.analyses] == [a.key.name for a in engine.ANALYSES]
    assert json.loads(_cli("version", "--json"))["data"]["engine"] == env.data.engine
