from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from typer.testing import CliRunner

from adperf.commands import app
from tests.conftest import FIXTURES

runner = CliRunner()
EXPORT = str(FIXTURES / "meta_export.csv")
FUTURE = (date.today() + timedelta(days=2)).isoformat()
TOMORROW = (date.today() + timedelta(days=1)).isoformat()

DAYS = [
    ("", "bad_day"),
    ("not-a-date", "bad_day"),
    ("2026-02-30", "bad_day"),
    ("0001-01-01", "bad_day"),
    ("1900-01-01", "bad_day"),
    ("2026-9-5", "bad_day"),
    ("2026-09-15T00:00:00Z", "bad_day"),
    ("２０２６-０９-１５", "bad_day"),
    (FUTURE, "future_day"),
    ("2099-01-01", "future_day"),
]
NUMBERS = [
    ("", "bad_number"),
    ("-1", "out_of_range"),
    ("+5", "bad_number"),
    (" 5", "bad_number"),
    ("5_0", "bad_number"),
    ("1.5", "bad_number"),
    ("٣", "bad_number"),
    ("1001", "out_of_range"),
    ("2147483648", "out_of_range"),
    ("4294967296", "out_of_range"),
    ("9" * 40, "out_of_range"),
]
RECOMMENDATION_IDS = [
    ("", "bad_id"),
    ("r_1", "bad_id"),
    ("a" * 65, "bad_id"),
    ("../../etc/passwd", "bad_id"),
    ("‮r-1", "bad_id"),
    ("r-😀", "bad_id"),
    ("x' OR '1'='1", "bad_id"),
]
ROUTE_IDS = [
    ("", "bad_id"),
    ("a b", "bad_id"),
    ("..", "bad_id"),
    ("../../etc/passwd", "bad_id"),
    ("‮abc", "bad_id"),
    ("😀", "bad_id"),
    ("a" * 129, "bad_id"),
]


def _cases() -> list[tuple[list[str], str, str]]:
    cases: list[tuple[list[str], str, str]] = []
    for command in ("run", "brief", "capabilities", "track-record", "changes"):
        cases += [([command, f"--as-of={value}"], "as_of", code) for value, code in DAYS]
    cases += [
        (["changes", f"--since={value}"], "since", code)
        for value, code in DAYS
        if code == "bad_day"
    ]
    cases += [(["run", f"--show={value}"], "show", code) for value, code in NUMBERS]
    cases += [(["changes", f"--show={value}"], "show", code) for value, code in NUMBERS]
    cases += [(["brief", f"--limit={value}"], "limit", code) for value, code in NUMBERS]
    cases += [(["brief", "--limit=0"], "limit", "out_of_range")]
    cases += [(["explain", "--", value], "id", code) for value, code in ROUTE_IDS]
    for verb in ("approve", "reject", "undo"):
        cases += [
            (["recommend", verb, "--", value], "id", code) for value, code in RECOMMENDATION_IDS
        ]
    for note in ("n" * 501, "a\tb", "a\u0007b", "a\x00b"):
        cases += [(["recommend", "approve", "r-1", f"--note={note}"], "note", "bad_text")]
    upload = ["ingest", "upload", EXPORT, "--yes"]
    cases += [
        ([*upload, f"--platform={value}"], "platform", "bad_choice")
        for value in ("bogus", "META", "../../x", "p" * 5000, "‮meta")
    ]
    cases += [
        ([*upload, f"--currency={value}"], "currency", "bad_text")
        for value in ("US DOLLAR", "€", "123", "U" * 10000, "‮USD", "USD'; DROP TABLE x;--")
    ]
    cases += [([*upload, f"--known-at={value}"], "known_at", code) for value, code in DAYS]
    cases += [
        ([*upload, f"--dimension={value}"], "dimension", "bad_text")
        for value in ("bad", "=x", "device=", "device=a=b", "bad name=A")
    ]
    cases += [([*upload, "--dimension=device=A", "--dimension=device=B"], "dimension", "bad_text")]
    return cases


CASES = _cases()


@pytest.mark.parametrize(
    ("args", "field", "code"), CASES, ids=[f"{a[0]}-{f}-{i}" for i, (a, f, _) in enumerate(CASES)]
)
def test_a_command_refuses_what_its_route_refuses_with_the_same_code(
    settings, args: list[str], field: str, code: str
) -> None:
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output
    lines = [line for line in result.stderr.splitlines() if line.strip()]
    assert len(lines) == 1 and lines[0].startswith("error: "), result.stderr
    assert result.stdout == ""
    assert not settings.ledger.exists()

    split = args.index("--") if "--" in args else len(args)
    answered = runner.invoke(app, [*args[:split], "--json", *args[split:]])
    assert answered.exit_code == 2, answered.output
    assert answered.stderr == ""
    body = json.loads(answered.stdout)
    assert body["data"]["kind"] == code
    assert body["data"]["code"] == f"input.{code}"
    assert body["data"]["field"] == field
    assert body["data"]["next_steps"]


@pytest.fixture
def history(settings, tmp_path):
    from tests.synthetic import day, day_exports

    for d in range(9):
        for s in day_exports(d):
            path = tmp_path / s.source_file
            s.frame.rename(columns={"device": "Screen"}).to_csv(path, index=False)
            args = ["ingest", "upload", str(path), "--known-at", day(d).isoformat(), "--yes"]
            if s.breakdown.dims:
                args += ["--dimension", "device=Screen"]
            _ok(*args)
    return day


def _ok(*args: str) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.stdout


def test_every_command_still_answers_a_valid_call(history) -> None:
    day = history
    as_of = f"--as-of={day(8).isoformat()}"
    out = _ok("run", as_of)
    assert _ok("run", as_of) == _ok("run", as_of, "--show=10")
    assert _ok("run", "--show=0", as_of)
    assert _ok("run", "--show=1000", as_of)
    assert _ok("brief", as_of) == _ok("brief", as_of, "--limit=5")
    assert _ok("brief", as_of, "--limit=1") and _ok("brief", as_of, "--limit=1000")
    assert _ok("run", as_of, "--show=-0") == _ok("run", as_of, "--show=0")
    assert _ok("capabilities", as_of)
    assert _ok("track-record", as_of)
    assert _ok("changes", as_of, f"--since={day(5).isoformat()}", "--show=3")
    assert _ok("run", f"--as-of={TOMORROW}")
    estimate = next(line.split()[0] for line in out.splitlines() if "(early forecast;" in line)
    assert "early forecast" in _ok("explain", estimate)
    rec = next(line.split()[0] for line in out.splitlines() if "favour" in line)
    approved = json.loads(_ok("recommend", "approve", rec, "--note=", "--json"))
    assert approved["data"]["verdict"] == "approved"
    assert "[pending]" in _ok("recommend", "undo", rec)
    assert "[rejected]" in _ok("recommend", "reject", rec, "--note=later\nplease")


def test_an_upload_takes_an_empty_platform_and_a_lower_case_currency_as_its_route_does(
    settings,
) -> None:
    out = _ok("ingest", "upload", EXPORT, "--platform=", "--currency=jpy", "--yes")
    assert "2 rows" in out
    assert settings.ledger.exists()


def test_service_status_with_json_names_the_missing_service(settings) -> None:
    result = runner.invoke(app, ["service", "status", "--json"])
    assert result.exit_code == 1 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"]["kind"] == "service_not_running"
    assert body["data"]["code"] == "env.service_not_running"
    plain = runner.invoke(app, ["service", "status"])
    assert (plain.exit_code, plain.stdout.strip()) == (1, "no service is running")
