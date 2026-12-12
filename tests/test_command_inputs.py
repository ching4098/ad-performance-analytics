from __future__ import annotations

import http.client
import json
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.backend import Remote
from adperf.commands import app
from adperf.config import Settings, get_settings
from adperf.contract.types import CONTRACT_VERSION
from adperf.service.app import Service
from tests.conftest import FIXTURES
from tests.synthetic import day, day_exports, ingest_day

runner = CliRunner()
EXPORT = FIXTURES / "meta_export.csv"
FUTURE = (date.today() + timedelta(days=2)).isoformat()
TOMORROW = (date.today() + timedelta(days=1)).isoformat()
TYPO = (
    "date,campaign_id,campaign_name,device,impressions,clicks,spend,currency\n"
    "2026-09-01,c1,Camp,mobile,100,5,2.5,USD\n"
    "2026-09-02,c1,Camp,mobile,100,5,2.5,USD\n"
)

DAYS = [
    "",
    "not-a-date",
    "2026-02-30",
    "0001-01-01",
    "1900-01-01",
    "2026-9-5",
    "2026-09-15T00:00:00Z",
    "２０２６-０９-１５",
    FUTURE,
    "2099-01-01",
]
NUMBERS = ["", "-1", "+5", " 5", "5_0", "1.5", "٣", "1001", "2147483648", "4294967296", "9" * 40]
RECOMMENDATION_IDS = [
    "",
    "r_1",
    "a" * 65,
    "../../etc/passwd",
    "‮r-1",
    "r-😀",
    "x' OR '1'='1",
]
ROUTE_IDS = ["a" * 129, "...", "x'y", "a%20b", "a@b", "a,b", "a=b"]
NOTES = ["n" * 501, "a\tb", "a\u0007b", "a\x00b"]
PLATFORMS = ["bogus", "META", "../../x", "p" * 5000, "‮meta"]
CURRENCIES = ["US DOLLAR", "€", "123", "U" * 10000, "‮USD", "USD'; DROP TABLE x;--"]
DIMENSIONS = [
    ["bad"],
    ["=x"],
    ["device="],
    ["device=a=b"],
    ["bad name=A"],
    ["device=A", "device=B"],
]
ANSWERED = {
    "run": ("run", "run"),
    "brief": ("brief", "recommendations"),
    "capabilities": ("capabilities", "readiness"),
    "track-record": ("track-record", "track-record"),
    "changes": ("changes", "changes"),
}
VERDICTS = {"approve": "approved", "reject": "rejected", "undo": "pending"}

Twin = tuple[str, str, bytes | None, str | None]


def _query(path: str, **values: str | list[str]) -> str:
    return f"/{path}?{urlencode(values, doseq=True)}"


def _decision(**body: str) -> Twin:
    return ("POST", "/decision", json.dumps(body).encode(), "application/json")


def _cases() -> list[tuple[list[str], str, Twin]]:
    cases: list[tuple[list[str], str, Twin]] = []
    for command, (name, path) in ANSWERED.items():
        cases += [
            ([command, f"--as-of={v}"], name, ("GET", _query(path, as_of=v), None, None))
            for v in DAYS
        ]
    cases += [
        (["changes", f"--since={v}"], "changes", ("GET", _query("changes", since=v), None, None))
        for v in DAYS[:8]
    ]
    for command, name in (("run", "run"), ("changes", "changes")):
        cases += [
            ([command, f"--show={v}"], name, ("GET", _query("run", show=v), None, None))
            for v in NUMBERS
        ]
    cases += [
        (
            ["brief", f"--limit={v}"],
            "brief",
            ("GET", _query("recommendations", limit=v), None, None),
        )
        for v in [*NUMBERS, "0"]
    ]
    cases += [
        (["explain", "--", v], "explain", ("GET", "/why/" + v, None, None)) for v in ROUTE_IDS
    ]
    for verb, verdict in VERDICTS.items():
        cases += [
            (["recommend", verb, "--", v], "decision", _decision(id=v, verdict=verdict))
            for v in RECOMMENDATION_IDS
        ]
    cases += [
        (
            ["recommend", "approve", "r-1", f"--note={v}"],
            "decision",
            _decision(id="r-1", verdict="approved", note=v),
        )
        for v in NOTES
    ]
    upload = ["ingest", "upload", str(EXPORT), "--yes"]
    stream = "application/octet-stream"
    body = EXPORT.read_bytes()

    def preview(**values: str | list[str]) -> Twin:
        return ("POST", _query("uploads/preview", **values), body, stream)

    def sent(**values: str) -> Twin:
        payload = {"path": str(EXPORT), **values}
        return ("POST", "/uploads/preview", json.dumps(payload).encode(), "application/json")

    cases += [([*upload, f"--platform={v}"], "upload.preview", sent(platform=v)) for v in PLATFORMS]
    cases += [
        ([*upload, f"--currency={v}"], "upload.preview", sent(currency=v)) for v in CURRENCIES
    ]
    cases += [([*upload, f"--known-at={v}"], "upload.preview", preview(known_at=v)) for v in DAYS]
    cases += [
        (
            [*upload, *(f"--dimension={v}" for v in values)],
            "upload.preview",
            preview(dimension=values),
        )
        for values in DIMENSIONS
    ]
    return cases


CASES = _cases()


class Route:
    def __init__(self, svc: Service) -> None:
        self.svc = svc

    def ask(self, twin: Twin) -> tuple[int, dict]:
        method, path, body, content_type = twin
        headers = {"Authorization": f"Bearer {self.svc.token}"}
        if content_type:
            headers["Content-Type"] = content_type
        conn = http.client.HTTPConnection("127.0.0.1", self.svc.port, timeout=60)
        try:
            conn.request(method, path, body=body, headers=headers)
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()


@pytest.fixture(scope="module")
def route(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Route]:
    root = tmp_path_factory.mktemp("route")
    svc = Service(
        Settings(data_dir=root / "data", service_dir=root / "state", contact="test@example.com")
    )
    svc.start()
    yield Route(svc)
    svc.stop()


@pytest.fixture
def alone(settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("ADPERF_SERVICE_DIR", str(tmp_path / "state"))
    get_settings.cache_clear()
    return get_settings()


def _json_args(args: list[str]) -> list[str]:
    split = args.index("--") if "--" in args else len(args)
    return [*args[:split], "--json", *args[split:]]


@pytest.mark.parametrize(
    ("args", "command", "twin"),
    CASES,
    ids=[f"{a[0]}-{a[1]}-{i}" for i, (a, _, _) in enumerate(CASES)],
)
def test_a_command_refuses_what_its_route_refuses_with_the_same_answer(
    alone: Settings, route: Route, args: list[str], command: str, twin: Twin
) -> None:
    status, answer = route.ask(twin)
    assert 400 <= status < 500, answer

    plain = runner.invoke(app, args)
    assert plain.exit_code == 2, plain.output
    lines = [line for line in plain.stderr.splitlines() if line.strip()]
    assert lines == [f"error: {answer['data']['text']}"]
    assert plain.stdout == ""
    assert not alone.ledger.exists()

    answered = runner.invoke(app, _json_args(args))
    assert answered.exit_code == 2, answered.output
    assert answered.stderr == ""
    body = json.loads(answered.stdout)
    assert body["data"] == answer["data"]
    assert body["command"] == command
    assert body["as_of"] == date.today().isoformat()


@pytest.fixture
def served(alone: Settings, tmp_path: Path) -> Iterator[Service]:
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(alone, Mode.read).con
    for d in range(9):
        ingest_day(ledger, d)
    engine.answer_run(ledger, as_of=day(8))
    ledger.close()
    svc = Service(alone.model_copy(update={"service_dir": tmp_path / "state"}))
    svc.start()
    yield svc
    svc.stop()


def _both_ways(svc: Service, args: list[str]) -> list[dict]:
    answers = []
    for stopped in (False, True):
        if stopped:
            svc.stop()
        result = runner.invoke(app, _json_args(args))
        assert result.stderr == "" and result.exit_code == 2, result.output
        answers.append(json.loads(result.stdout)["data"])
        plain = runner.invoke(app, args)
        assert plain.exit_code == 2 and plain.stderr.startswith("error: "), plain.output
    return answers


def test_since_after_the_answered_day_is_refused_alike_by_route_served_and_local_command(
    served: Service,
) -> None:
    route = Route(served)
    as_of, since = day(5).isoformat(), day(7).isoformat()
    status, answer = route.ask(("GET", _query("changes", as_of=as_of, since=since), None, None))
    assert status == 400 and answer["data"]["kind"] == "since_after_answer"
    assert answer["data"]["field"] == "since"
    args = ["changes", f"--as-of={as_of}", f"--since={since}"]
    assert _both_ways(served, args) == [answer["data"], answer["data"]]


def test_a_second_different_verdict_is_refused_alike_by_route_served_and_local_command(
    served: Service,
) -> None:
    route = Route(served)
    status, env = route.ask(("GET", _query("run", as_of=day(8).isoformat()), None, None))
    assert status == 200
    rec = env["data"]["recommendations"][0]["recommendation_id"]
    status, first = route.ask(_decision(id=rec, verdict="approved"))
    assert status == 200 and first["data"]["verdict"] == "approved"
    assert first["data"]["outcome"] == "recorded"
    status, again = route.ask(_decision(id=rec, verdict="approved", note="a different note"))
    assert status == 200 and again["data"]["verdict"] == "approved"
    assert again["data"]["outcome"] == "already_recorded"
    status, answer = route.ask(_decision(id=rec, verdict="rejected"))
    assert status == 409 and answer["data"]["kind"] == "already_decided"
    assert _both_ways(served, ["recommend", "reject", rec]) == [answer["data"], answer["data"]]


def test_an_undo_reopens_a_decision_for_another_verdict(served: Service) -> None:
    from adperf.backend import Local
    from adperf.inputs.types import RecommendationId

    served.stop()
    local = Local(lambda text: None)
    out = runner.invoke(app, ["run", f"--as-of={day(8).isoformat()}", "--json"])
    rec = RecommendationId(
        json.loads(out.stdout)["data"]["recommendations"][0]["recommendation_id"]
    )
    assert local.decide(rec, "rejected", None).data.outcome == "recorded"
    repeated = local.decide(rec, "rejected", "a different note")
    assert (repeated.data.verdict, repeated.data.outcome) == ("rejected", "already_recorded")
    again = runner.invoke(app, ["recommend", "reject", rec])
    assert again.exit_code == 0 and "already recorded" in again.stdout
    refused = runner.invoke(app, ["recommend", "approve", rec, "--json"])
    assert refused.exit_code == 2
    assert json.loads(refused.stdout)["data"]["kind"] == "already_decided"
    assert local.decide(rec, "pending", None).data.verdict == "pending"
    assert local.decide(rec, "approved", None).data.verdict == "approved"
    assert "[approved]" in runner.invoke(app, ["recommend", "approve", rec]).stdout


def test_json_answers_an_unknown_estimate_and_an_empty_ledger_as_the_route_does(
    alone: Settings, route: Route
) -> None:
    status, unknown = route.ask(("GET", "/why/nosuch", None, None))
    assert status == 404
    result = runner.invoke(app, ["explain", "--json", "nosuch"])
    assert result.exit_code == 1 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"] == unknown["data"] and body["command"] == "explain"

    status, empty = route.ask(("GET", "/run", None, None))
    assert status == 200 and empty["data"]["state"] == "empty"
    for command in ("run", "brief", "capabilities", "track-record", "changes"):
        result = runner.invoke(app, [command, "--json"])
        assert result.exit_code == 1 and result.stderr == ""
        body = json.loads(result.stdout)
        assert body["data"] == empty["data"] and body["command"] == command
        plain = runner.invoke(app, [command])
        assert plain.exit_code == 1 and plain.stderr.startswith("error: Nothing")


@pytest.fixture
def history(alone: Settings, tmp_path: Path):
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
    alone: Settings,
) -> None:
    out = _ok("ingest", "upload", str(EXPORT), "--platform=", "--currency=jpy", "--yes")
    assert "2 rows" in out
    assert alone.ledger.exists()


def test_an_upload_refuses_a_breakdown_header_the_file_does_not_have_as_its_route_does(
    alone: Settings, route: Route
) -> None:
    status, answer = route.ask(
        (
            "POST",
            _query("uploads/preview", name=EXPORT.name, platform="generic", dimension="age=Age"),
            EXPORT.read_bytes(),
            "application/octet-stream",
        )
    )
    assert status == 400 and answer["data"]["kind"] == "bad_text"
    args = ["ingest", "upload", str(EXPORT), "--platform=generic", "--dimension=age=Age"]
    result = runner.invoke(app, [*args, "--json", "--yes"])
    assert result.exit_code == 2 and json.loads(result.stdout)["data"] == answer["data"]
    assert not alone.ledger.exists()


def test_service_status_with_json_names_the_missing_service(alone: Settings) -> None:
    result = runner.invoke(app, ["service", "status", "--json"])
    assert result.exit_code == 1 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"]["kind"] == "service_not_running"
    assert body["data"]["code"] == "env.service_not_running"
    assert body["command"] == "hello" and body["as_of"] == date.today().isoformat()
    plain = runner.invoke(app, ["service", "status"])
    assert (plain.exit_code, plain.stdout.strip()) == (1, "no service is running")


@pytest.mark.parametrize("name", ["no-such-file.csv", "."])
def test_an_upload_of_a_file_that_cannot_be_read_answers_with_json(alone: Settings, name) -> None:
    result = runner.invoke(app, ["ingest", "upload", name, "--yes", "--json"])
    assert result.exit_code == 2 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"]["kind"] == "unreadable_file" and body["command"] == "upload.preview"
    plain = runner.invoke(app, ["ingest", "upload", name, "--yes"])
    assert plain.exit_code == 2 and plain.stderr.startswith("error: ")


@pytest.fixture
def ledgered(alone: Settings) -> Settings:
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(alone, Mode.read).con
    for d in range(9):
        ingest_day(ledger, d)
    engine.answer_run(ledger, as_of=day(8))
    ledger.close()
    return alone


def test_the_engine_refuses_since_after_the_answered_day_on_its_own(ledgered: Settings) -> None:
    from adperf.errors import Refusal
    from adperf.ledger import Mode, open_ledger

    ledger = open_ledger(ledgered, Mode.read).con
    try:
        with pytest.raises(Refusal) as refused:
            engine.answer_changes(ledger, as_of=day(5), since=day(7))
    finally:
        ledger.close()
    assert refused.value.code == "since_after_answer" and refused.value.field == "since"


def test_the_local_backend_refuses_since_after_the_answered_day_before_the_engine_answers(
    ledgered: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from adperf.backend import Local
    from adperf.errors import Refusal
    from adperf.inputs.types import AsOf, Day

    def never(*args: object, **kwargs: object) -> None:
        raise AssertionError("the engine was asked")

    monkeypatch.setattr(engine, "answer_changes", never)
    with pytest.raises(Refusal) as refused:
        Local(lambda text: None).changes(AsOf(day(5)), Day(day(7)))
    assert refused.value.code == "since_after_answer" and refused.value.field == "since"
    with pytest.raises(Refusal):
        Local(lambda text: None).changes(None, Day(date.today()))


class _Held:
    def run(self, *args: object) -> None:
        from adperf.contract.types import Code
        from adperf.errors import Refusal

        raise Refusal(Code.ledger_locked)


def test_a_held_ledger_answers_ledger_locked_with_json(
    alone: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from adperf import backend
    from adperf.contract.types import Code
    from adperf.errors import Refusal

    monkeypatch.setattr(backend, "choose", lambda **kw: _Held())
    result = runner.invoke(app, ["run", "--json"])
    assert result.exit_code == 1 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"] == Refusal(Code.ledger_locked).payload().model_dump(mode="json")
    assert body["command"] == "run" and body["as_of"] == date.today().isoformat()
    plain = runner.invoke(app, ["run"])
    assert plain.exit_code == 1 and "adperf service stop" in plain.stderr


def test_analyze_ctr_without_a_built_mart_says_to_build_first(alone: Settings) -> None:
    result = runner.invoke(app, ["analyze", "ctr", "--dataset=nosuch"])
    assert result.exit_code == 1, result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert result.stderr.strip() == "error: no rows for dataset 'nosuch'; run `adperf build` first"


def _dead_service() -> Remote:
    import socket

    from adperf.service.state import ServiceInfo

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return Remote(
        ServiceInfo(
            pid=1, port=port, token="t", service_id="s", engine="e", contract=CONTRACT_VERSION
        )
    )


def test_a_service_that_does_not_answer_is_service_not_running_with_json(
    alone: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from adperf import backend

    monkeypatch.setattr(backend, "choose", lambda **kw: _dead_service())
    result = runner.invoke(app, ["run", "--json"])
    assert result.exit_code == 1 and result.stderr == ""
    body = json.loads(result.stdout)
    assert body["data"]["kind"] == "service_not_running"
    assert body["data"]["text"].startswith("the adperf service did not answer: ")
    assert body["command"] == "run"
    plain = runner.invoke(app, ["run"])
    assert plain.exit_code == 1
    assert plain.stderr.startswith("error: the adperf service did not answer: ")


def test_a_job_that_failed_after_a_202_is_answered_with_its_say() -> None:
    from adperf.contract.types import Envelope, Job, Rec, Say
    from adperf.errors import Unanswered

    say = Say(code="job.failed", text="The job did not finish.")
    failed = Job(id="j1", kind="decide", state="failed", say=say)
    with pytest.raises(Unanswered) as unanswered:
        _dead_service().result(failed, Envelope[Rec])
    assert unanswered.value.say == say


def test_a_named_header_the_platform_would_alias_is_still_refused_when_misspelt(
    alone: Settings, route: Route
) -> None:
    status, answer = route.ask(
        (
            "POST",
            _query(
                "uploads/preview", name="typo.csv", platform="generic", dimension="device=devise"
            ),
            TYPO.encode(),
            "application/octet-stream",
        )
    )
    assert status == 400 and answer["data"]["kind"] == "bad_text"
    assert answer["data"]["field"] == "dimensions"
    path = alone.data_dir / "typo.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TYPO, encoding="utf-8")
    args = ["ingest", "upload", str(path), "--platform=generic", "--dimension=device=devise"]
    result = runner.invoke(app, [*args, "--json", "--yes"])
    assert result.exit_code == 2 and json.loads(result.stdout)["data"] == answer["data"]
    assert not alone.ledger.exists()
    assert "2 rows" in _ok(
        "ingest", "upload", str(path), "--platform=generic", "--dimension=device=device", "--yes"
    )


@pytest.mark.parametrize("header", ["DEVICE", "Device", ' "device" ', "device  "])
def test_a_named_header_that_differs_from_the_file_only_in_case_spacing_or_quotes_is_accepted(
    tmp_path: Path, header: str
) -> None:
    path = tmp_path / "typo.csv"
    path.write_text(TYPO, encoding="utf-8")
    prepared = engine.prepare_upload(
        path,
        platform="generic",
        known_at=date.today(),
        dimensions={"device": header},
        today=date.today(),
    )
    assert prepared.breakdown.dims == ("device",)
