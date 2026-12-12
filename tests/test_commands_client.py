from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.config import get_settings
from adperf.contract.types import Code
from adperf.errors import Refusal
from adperf.ledger import Mode, open_ledger
from adperf.service import routes, state
from adperf.service.app import Service
from tests.conftest import FIXTURES
from tests.synthetic import day, ingest_day

runner = CliRunner()
META = FIXTURES / "meta_export.csv"

ANSWERS = [
    ["run"],
    ["run", "--show", "3"],
    ["brief"],
    ["brief", "--limit", "2"],
    ["changes"],
    ["changes", "--since", day(2).isoformat()],
    ["track-record"],
    ["capabilities"],
    ["capabilities", "--as-of", day(8).isoformat()],
]


def _cmd(*args: str):
    return runner.invoke(app, list(args))


@pytest.fixture
def history(settings):
    con = open_ledger(settings, Mode.read).con
    for d in range(9):
        ingest_day(con, d)
    con.close()
    return settings


@pytest.fixture
def start_service(monkeypatch, tmp_path) -> Callable[[], Service]:
    monkeypatch.setenv("ADPERF_SERVICE_DIR", str(tmp_path / "state"))
    get_settings.cache_clear()
    started: list[Service] = []

    def start() -> Service:
        svc = Service(get_settings())
        svc.start()
        started.append(svc)
        return svc

    yield start
    for svc in started:
        if not svc.stopped.is_set():
            svc.stop()


def hold_ledger(monkeypatch) -> None:
    def held(*args, **kwargs):
        raise Refusal(Code.ledger_locked, "held by the service")

    monkeypatch.setattr("adperf.ledger.open_ledger", held)


def _twice(*args: str) -> tuple[int, str, str]:
    _cmd(*args)
    result = _cmd(*args)
    return result.exit_code, result.stdout, result.stderr


@pytest.mark.parametrize("flag", [[], ["--json"]])
def test_a_served_answer_prints_exactly_what_the_in_process_commands_print(
    history, start_service, flag, monkeypatch
):
    expected = {tuple(a): _twice(*a, *flag) for a in ANSWERS}
    assert all(code == 0 and out for code, out, _ in expected.values())

    start_service()
    hold_ledger(monkeypatch)
    for a in ANSWERS:
        result = _cmd(*a, *flag)
        assert (result.exit_code, result.stdout) == expected[tuple(a)][:2], a


def test_a_question_with_no_answer_yet_is_waited_on_and_the_answer_printed(
    history, start_service, monkeypatch
):
    svc = start_service()

    with monkeypatch.context() as held:
        hold_ledger(held)
        served = _cmd("track-record", "--json")
    svc.stop()
    local = _cmd("track-record", "--json")

    assert served.exit_code == 0, served.stderr
    assert served.stdout == local.stdout
    assert json.loads(served.stdout)["command"] == "track-record"


def test_a_failed_recompute_is_printed_and_exits_non_zero(history, start_service, monkeypatch):
    start_service()
    hold_ledger(monkeypatch)

    def failing(con, plan):
        raise RuntimeError("the model broke")

    monkeypatch.setattr(engine, "answer", failing)
    result = _cmd("track-record")

    assert result.exit_code != 0
    assert "the model broke" in result.stderr
    assert "Traceback" not in result.stderr


def test_with_no_service_the_script_command_answers_in_process(history):
    result = _cmd("track-record")

    assert result.exit_code == 0
    assert result.stdout.strip()


def test_a_stale_service_file_is_ignored(history, tmp_path, monkeypatch):
    monkeypatch.setenv("ADPERF_SERVICE_DIR", str(tmp_path / "state"))
    get_settings.cache_clear()
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    state.write_info(
        get_settings(),
        state.ServiceInfo(
            pid=gone.pid, port=9, token="t", service_id="s", engine="0", contract="1.4.0"
        ),
    )

    result = _cmd("track-record")

    assert result.exit_code == 0, result.stderr
    assert result.stdout.strip()


def test_explain_through_the_service_matches_in_process_and_refuses_the_same_way(
    history, start_service, monkeypatch
):
    _twice("run")
    con = open_ledger(history, Mode.read).con
    row = con.execute("SELECT estimate_id FROM engine.estimates LIMIT 1").fetchone()
    con.close()
    assert row is not None
    known = [("explain", row[0]), ("explain", row[0], "--json"), ("explain", "nope")]
    local = {a: _cmd(*a) for a in known}
    assert local[known[0]].exit_code == 0 and local[known[2]].exit_code == 1

    start_service()
    hold_ledger(monkeypatch)
    for a in known:
        served = _cmd(*a)
        assert (served.exit_code, served.stdout, served.stderr) == (
            local[a].exit_code,
            local[a].stdout,
            local[a].stderr,
        ), a


def test_decisions_through_the_service_print_what_the_in_process_commands_print(
    history, start_service, monkeypatch
):
    _twice("run")
    rec_id = json.loads(_cmd("run", "--json").stdout)["data"]["recommendations"][0][
        "recommendation_id"
    ]
    verbs = ("approve", "undo", "reject", "undo")
    local = [_cmd("recommend", v, rec_id) for v in verbs]
    unknown = _cmd("recommend", "approve", "zzzz")
    assert all(r.exit_code == 0 for r in local) and unknown.exit_code == 2

    start_service()
    hold_ledger(monkeypatch)
    for verb, expected in zip(verbs, local, strict=True):
        served = _cmd("recommend", verb, rec_id)
        assert (served.exit_code, served.stdout) == (0, expected.stdout)
    refused = _cmd("recommend", "approve", "zzzz")
    assert (refused.exit_code, refused.stderr) == (2, unknown.stderr)


def test_a_decision_that_outlives_the_wait_prints_the_recommendation_as_recorded(
    history, start_service, monkeypatch
):
    _twice("run")
    rec_id = json.loads(_cmd("run", "--json").stdout)["data"]["recommendations"][0][
        "recommendation_id"
    ]
    prefix = rec_id[:6]
    verbs = ("approve", "undo", "reject", "undo")
    local = [_cmd("recommend", v, prefix) for v in verbs]
    assert all(r.exit_code == 0 for r in local)
    assert rec_id in local[0].stdout

    start_service()
    hold_ledger(monkeypatch)
    monkeypatch.setattr(routes, "DECISION_WAIT", 0.0)
    served = [_cmd("recommend", v, prefix) for v in verbs]

    assert [(r.exit_code, r.stdout) for r in served] == [(r.exit_code, r.stdout) for r in local]


@pytest.mark.parametrize("flag", [[], ["--json"]])
@pytest.mark.parametrize("answer", ANSWERS, ids=lambda a: " ".join(a))
def test_a_first_served_answer_on_a_cold_ledger_prints_what_a_first_in_process_answer_prints(
    history, start_service, monkeypatch, tmp_path, answer, flag
):
    if answer[0] == "brief":
        _cmd("run")
        con = open_ledger(history, Mode.read).con
        con.execute("DELETE FROM engine.answers")
        con.close()
    cold = tmp_path / "cold.duckdb"
    shutil.copy(history.ledger, cold)
    local = _cmd(*answer, *flag)
    assert local.exit_code == 0 and local.stdout
    shutil.copy(cold, history.ledger)

    start_service()
    hold_ledger(monkeypatch)
    served = _cmd(*answer, *flag)

    assert (served.exit_code, served.stdout) == (local.exit_code, local.stdout)


def _fresh_ledger(monkeypatch, tmp_path: Path, name: str) -> None:
    monkeypatch.setenv("ADPERF_DATA_DIR", str(tmp_path / name / "data"))
    monkeypatch.setenv("ADPERF_SERVICE_DIR", str(tmp_path / name / "state"))
    get_settings.cache_clear()


UPLOADS = [
    ["--yes"],
    ["--yes", "--json"],
    ["--json"],
]


@pytest.mark.parametrize("flags", UPLOADS)
def test_an_upload_through_the_service_prints_what_the_in_process_commands_print(
    settings, monkeypatch, tmp_path, flags
):
    args = ["ingest", "upload", str(META), "--platform", "meta", *flags]
    _fresh_ledger(monkeypatch, tmp_path, "local")
    local = [_cmd(*args), _cmd(*args)]
    assert local[0].exit_code == 0

    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        hold_ledger(monkeypatch)
        served = [_cmd(*args), _cmd(*args)]
    finally:
        svc.stop()

    assert [(r.exit_code, r.stdout) for r in served] == [(r.exit_code, r.stdout) for r in local]


def test_an_accepted_block_commits_through_the_service_as_it_does_in_process(
    settings, monkeypatch, tmp_path
):
    args = ["ingest", "upload", str(META), "--platform", "google_ads"]
    accepted = [*args, "--accept", "measure_lost", "--yes"]
    _fresh_ledger(monkeypatch, tmp_path, "local")
    local = _cmd(*accepted)
    assert local.exit_code == 0, local.output

    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        hold_ledger(monkeypatch)
        refused = _cmd(*args, "--yes")
        served = _cmd(*accepted)
    finally:
        svc.stop()

    assert refused.exit_code != 0 and "measure_lost" in refused.output
    assert (served.exit_code, served.stdout) == (0, local.stdout)
    con = open_ledger(get_settings(), Mode.read).con
    try:
        assert con.execute("SELECT count(*) FROM raw.upload_delivery").fetchone() == (2,)
    finally:
        con.close()


def test_an_upload_with_a_custom_mapping_still_names_the_stop_command(
    history, start_service, tmp_path, monkeypatch
):
    mapping = tmp_path / "map.yaml"
    bundled = Path(__file__).parents[1] / "src" / "adperf" / "mappings" / "meta.yaml"
    mapping.write_text(bundled.read_text(encoding="utf-8"), encoding="utf-8")
    start_service()
    hold_ledger(monkeypatch)

    result = _cmd("ingest", "upload", str(META), "--platform", "meta", "--mapping", str(mapping))

    assert result.exit_code == 1
    assert "adperf service stop" in result.stderr


def test_the_served_path_never_imports_the_engine(history, start_service, tmp_path):
    _twice("capabilities")
    start_service()
    code = (
        "import sys\n"
        "from adperf.commands import app\n"
        "try:\n"
        "    app(['capabilities'])\n"
        "finally:\n"
        "    names = ('pandas', 'numpy', 'duckdb', 'adperf.engine')\n"
        "    loaded = [m for m in names if m in sys.modules]\n"
        "    print('LOADED', loaded, file=sys.stderr)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ},
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert done.returncode == 0, done.stderr
    assert "LOADED []" in done.stderr
    assert done.stdout.strip()


def test_an_in_process_decision_is_dated_the_day_the_ledger_resolved_it_against(settings):
    from adperf.backend import Local

    con = open_ledger(settings, Mode.read).con
    for d in range(9):
        ingest_day(con, d)
    rec = engine.answer_run(con, as_of=day(8)).data.recommendations[0]
    con.close()

    env = Local(lambda text: None).decide(rec.recommendation_id, "approved", None)

    assert env.command == "decision"
    assert env.as_of == day(8)


def test_an_in_process_decision_on_no_recommendation_names_the_id_field(settings):
    from adperf.backend import Local
    from adperf.contract.types import Code
    from adperf.errors import Refusal

    con = open_ledger(settings, Mode.read).con
    for d in range(9):
        ingest_day(con, d)
    con.close()

    with pytest.raises(Refusal) as refused:
        Local(lambda text: None).decide("ffff", "approved", None)

    assert (refused.value.code, refused.value.field) == (Code.unknown_recommendation, "id")


GROWN = "added_by_a_later_minor"


def _grown(node):
    if isinstance(node, dict):
        return {**{k: _grown(v) for k, v in node.items()}, GROWN: 1}
    if isinstance(node, list):
        return [_grown(v) for v in node]
    return node


@pytest.fixture
def later_minor(monkeypatch):
    from adperf.backend import Remote

    plain = Remote.request

    def request(self, *args, **kwargs):
        status, raw = plain(self, *args, **kwargs)
        if "/events" in args[1]:
            return status, raw
        return status, json.dumps(_grown(json.loads(raw))).encode()

    monkeypatch.setattr(Remote, "request", request)


@pytest.mark.parametrize("flag", [[], ["--json"]])
def test_a_reader_prints_the_same_when_a_later_minor_adds_fields_at_every_depth(
    history, start_service, later_minor, flag, monkeypatch
):
    expected = {tuple(a): _twice(*a, *flag) for a in ANSWERS}

    start_service()
    hold_ledger(monkeypatch)
    for a in ANSWERS:
        result = _cmd(*a, *flag)
        assert (result.exit_code, result.stdout) == expected[tuple(a)][:2], a


def test_a_reader_prints_the_same_when_a_later_minor_adds_fields_to_a_finished_job(
    history, start_service, later_minor, monkeypatch
):
    svc = start_service()
    with monkeypatch.context() as held:
        hold_ledger(held)
        served = _cmd("track-record", "--json")
    svc.stop()
    local = _cmd("track-record", "--json")

    assert served.exit_code == 0, served.stderr
    assert served.stdout == local.stdout
    assert GROWN not in served.stdout


def test_a_decision_through_the_service_prints_the_same_when_a_later_minor_adds_fields(
    history, start_service, later_minor, monkeypatch
):
    start_service()
    hold_ledger(monkeypatch)
    shown = _cmd("run", "--json")
    rec = json.loads(shown.stdout)["data"]["recommendations"][0]["recommendation_id"]

    result = _cmd("recommend", "approve", rec)

    assert result.exit_code == 0, result.stdout + result.stderr
    assert GROWN not in result.stdout


def test_a_cold_answer_still_prints_when_the_service_has_already_dropped_the_job_result(
    history, start_service, monkeypatch
):
    from adperf.service import jobs

    monkeypatch.setattr(jobs, "RESULT_TTL", 0.0)
    svc = start_service()
    with monkeypatch.context() as held:
        hold_ledger(held)
        served = _cmd("track-record", "--json")
    svc.stop()
    local = _cmd("track-record", "--json")

    assert served.exit_code == 0, served.stderr
    assert served.stdout == local.stdout


def test_a_decision_read_after_the_result_expired_prints_what_the_in_process_commands_print(
    history, start_service, monkeypatch
):
    from adperf.service import jobs

    _twice("run")
    rec_id = json.loads(_cmd("run", "--json").stdout)["data"]["recommendations"][0][
        "recommendation_id"
    ]
    local = _cmd("recommend", "approve", rec_id[:6])
    assert local.exit_code == 0

    monkeypatch.setattr(jobs, "RESULT_TTL", 0.0)
    monkeypatch.setattr(routes, "DECISION_WAIT", 0.0)
    svc = start_service()
    hold_ledger(monkeypatch)
    served = _cmd("recommend", "approve", rec_id[:6])
    svc.stop()

    assert served.exit_code == local.exit_code, served.stderr
    assert served.stdout == local.stdout.rstrip("\n") + "  (already recorded, nothing changed)\n"


@pytest.mark.parametrize("flags", UPLOADS[:2])
def test_an_upload_commit_read_after_the_result_expired_prints_what_the_in_process_commands_print(
    settings, monkeypatch, tmp_path, flags
):
    from adperf.service import jobs

    args = ["ingest", "upload", str(META), "--platform", "meta", *flags]
    _fresh_ledger(monkeypatch, tmp_path, "local")
    local = [_cmd(*args), _cmd(*args)]
    assert local[0].exit_code == 0

    monkeypatch.setattr(jobs, "RESULT_TTL", 0.0)
    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        hold_ledger(monkeypatch)
        served = [_cmd(*args), _cmd(*args)]
    finally:
        svc.stop()

    assert [(r.exit_code, r.stdout) for r in served] == [(r.exit_code, r.stdout) for r in local]


def test_a_job_result_the_reader_cannot_understand_fails_loudly(
    history, start_service, monkeypatch
):
    from adperf.backend import Remote

    plain = Remote.request

    def request(self, *args, **kwargs):
        status, raw = plain(self, *args, **kwargs)
        if "/jobs/" in f"/{args[1]}":
            body = json.loads(raw)
            if "result" in body["data"]:
                body["data"]["result"]["command"] = "from-a-newer-service"
            raw = json.dumps(body).encode()
        return status, raw

    monkeypatch.setattr(Remote, "request", request)
    start_service()
    hold_ledger(monkeypatch)

    result = _cmd("track-record")

    assert result.exit_code == 1
    assert "could not read" in result.stderr
    assert "Done." not in result.stderr


EMPTY_SENTENCE = "Nothing has been uploaded yet. Upload an export to begin."
EMPTY_ANSWERS = [["run"], ["brief"], ["changes"], ["track-record"], ["capabilities"]]


@pytest.mark.parametrize("answer", EMPTY_ANSWERS, ids=lambda a: " ".join(a))
def test_an_empty_ledger_in_process_prints_the_sentence_and_exits_non_zero(
    settings, monkeypatch, tmp_path, answer
):
    _fresh_ledger(monkeypatch, tmp_path, "local")
    result = _cmd(*answer)

    assert result.exit_code != 0
    assert EMPTY_SENTENCE in result.output


@pytest.mark.parametrize("answer", EMPTY_ANSWERS, ids=lambda a: " ".join(a))
def test_an_empty_ledger_through_the_service_prints_the_same_sentence_and_exits_the_same(
    settings, monkeypatch, tmp_path, answer
):
    _fresh_ledger(monkeypatch, tmp_path, "local")
    local = _cmd(*answer)
    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        hold_ledger(monkeypatch)
        served = _cmd(*answer)
    finally:
        svc.stop()

    assert served.exit_code != 0
    assert EMPTY_SENTENCE in served.output
    assert "validation error" not in served.output.lower()
    assert (served.exit_code, served.output) == (local.exit_code, local.output)


def test_an_empty_ledger_with_json_through_the_service_fails_the_same_way(
    settings, monkeypatch, tmp_path
):
    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        served = _cmd("run", "--json")
    finally:
        svc.stop()

    assert served.exit_code != 0
    assert EMPTY_SENTENCE in served.output


def test_the_remote_client_raises_the_engines_error_for_an_empty_answer():
    from adperf.backend import Remote
    from adperf.contract.types import Envelope, RunPayload

    body = json.dumps(
        {
            "contract": "1.10.0",
            "command": "run",
            "as_of": "2026-03-02",
            "data": {
                "state": "empty",
                "reason": {
                    "code": "no_uploads",
                    "say": {"code": "unmet.no_uploads", "text": EMPTY_SENTENCE},
                    "next_steps": [],
                    "reminders": [],
                },
            },
        }
    ).encode()
    remote = Remote.__new__(Remote)
    remote.request = lambda method, target: (200, body)

    with pytest.raises(engine.EmptyLedger, match="Nothing has been uploaded yet"):
        remote._answer("run", {}, Envelope[RunPayload])


def test_the_script_commands_and_the_service_read_the_same_file_as_the_same_platform_and_upload(
    settings, monkeypatch, tmp_path
):
    _fresh_ledger(monkeypatch, tmp_path, "local")
    command = json.loads(
        _cmd("ingest", "upload", str(META), "--known-at", "2026-03-02", "--json").stdout
    )["data"]

    _fresh_ledger(monkeypatch, tmp_path, "served")
    svc = Service(get_settings())
    svc.start()
    try:
        hold_ledger(monkeypatch)
        served_command = json.loads(
            _cmd("ingest", "upload", str(META), "--known-at", "2026-03-02", "--json").stdout
        )["data"]
        conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=60)
        conn.request(
            "POST",
            "/uploads/preview?name=meta_export.csv&known_at=2026-03-02",
            body=META.read_bytes(),
            headers={
                "Authorization": f"Bearer {svc.token}",
                "Content-Type": "application/octet-stream",
            },
        )
        response = conn.getresponse()
        status, raw = response.status, response.read()
        conn.close()
    finally:
        svc.stop()

    raw_route = json.loads(raw)["data"]
    assert status == 200
    assert (command["platform"], command["upload_id"]) == ("meta", raw_route["upload_id"])
    assert (served_command["platform"], served_command["upload_id"]) == (
        command["platform"],
        command["upload_id"],
    )
    assert raw_route["platform"] == "meta"
