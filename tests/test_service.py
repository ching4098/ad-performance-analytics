from __future__ import annotations

import http.client
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from adperf import engine
from adperf.contract.types import (
    AnyEnvelope,
    Computing,
    EventsPayload,
    HelloPayload,
    Job,
    JobsPayload,
    Say,
    StaleAnswer,
)
from adperf.service import state
from adperf.service.app import Service
from adperf.service.jobs import Done
from tests.conftest import FIXTURES
from tests.synthetic import day, ingest_day

ANY = TypeAdapter(AnyEnvelope)
AS_OF = day(8).isoformat()
META = FIXTURES / "meta_export.csv"


class Client:
    def __init__(self, svc: Service) -> None:
        self.svc = svc

    def call(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
        token: str | None = "",
        content_type: str | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        sent = dict(headers or {})
        if token == "":
            token = self.svc.token
        if token is not None:
            sent["Authorization"] = f"Bearer {token}"
        if body is not None:
            sent["Content-Type"] = content_type or "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", self.svc.port, timeout=60)
        try:
            conn.request(method, path, body=body, headers=sent)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def get(self, path: str, **kw):
        status, _, raw = self.call("GET", path, **kw)
        return status, ANY.validate_json(raw)

    def post(self, path: str, payload: dict, **kw):
        status, _, raw = self.call("POST", path, body=json.dumps(payload).encode(), **kw)
        return status, ANY.validate_json(raw)

    def events(self, after: int = 0, wait: float = 10.0) -> EventsPayload:
        status, env = self.get(f"/events?after={after}&wait={wait}")
        assert status == 200
        return env.data

    def until_job_done(self, job_id: str) -> Job:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            status, env = self.get(f"/jobs/{job_id}")
            assert status == 200
            if env.data.state in ("done", "failed"):
                return env.data
            time.sleep(0.05)
        raise AssertionError("job did not finish")


@pytest.fixture
def served(settings, tmp_path):
    ledger = engine_ledger(settings)
    for d in range(9):
        ingest_day(ledger, d)
    engine.answer_run(ledger, as_of=day(8))
    engine.answer_capabilities(ledger, as_of=day(8))
    ledger.close()
    started: list[Service] = []

    def start(**overrides) -> Service:
        svc = Service(settings.model_copy(update={"service_dir": tmp_path / "state", **overrides}))
        svc.start()
        started.append(svc)
        return svc

    yield start
    for svc in started:
        svc.stop()


def engine_ledger(settings):
    from adperf.ledger import connect_ledger

    return connect_ledger(settings=settings)


def test_every_request_needs_the_token_the_right_host_and_no_foreign_origin(served):
    svc = served()
    c = Client(svc)

    assert c.call("GET", "/hello", token=None)[0] == 401
    assert c.call("GET", "/hello", token="wrong")[0] == 401
    assert c.call("GET", f"/hello?token={svc.token}", token=None)[0] == 401
    assert c.call("GET", f"/hello?access_token={svc.token}", token="wrong")[0] == 401
    assert c.call("GET", "/hello", headers={"Host": "evil.example"})[0] == 421
    assert c.call("GET", "/hello", headers={"Host": f"localhost:{svc.port}"})[0] == 421
    assert c.call("GET", "/hello", headers={"Origin": "https://evil.example"})[0] == 403
    assert c.call("GET", "/hello", headers={"Origin": "null"})[0] == 403
    status, headers, body = c.call("GET", "/hello")
    assert status == 200
    assert not [h for h in headers if h.lower().startswith("access-control")]
    assert headers["Cache-Control"] == "no-store"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert c.call("OPTIONS", "/hello")[0] == 405
    assert c.call("DELETE", "/run")[0] == 405
    assert c.call("GET", "/nowhere")[0] == 404
    env = ANY.validate_json(body)
    assert isinstance(env.data, HelloPayload)
    assert env.data.contract == engine.version_view(day(0)).data.contract
    assert env.data.service_id == svc.service_id


def test_an_origin_the_user_allowed_is_let_in_but_still_gets_no_cors_headers(served):
    svc = served(service_origins=["tauri://localhost"])
    c = Client(svc)

    status, headers, _ = c.call("GET", "/hello", headers={"Origin": "tauri://localhost"})

    assert status == 200
    assert not [h for h in headers if h.lower().startswith("access-control")]
    assert c.call("GET", "/hello", headers={"Origin": "https://evil.example"})[0] == 403


def test_the_server_listens_on_loopback_only(served):
    svc = served()
    assert svc._http.server_address[0] == "127.0.0.1"


def test_body_limits_and_types_are_enforced(served):
    svc = served()
    c = Client(svc)

    assert c.call("POST", "/decision", body=b"{}", content_type="text/plain")[0] == 415
    status, _, _ = c.call("POST", "/decision", body=b"{not json")
    assert status == 400
    status, _, _ = c.call(
        "POST", "/decision", body=b"{}", headers={"Content-Length": str(1024 * 1024 + 1)}
    )
    assert status == 413


def _icacls_names(path: Path) -> list[str]:
    out = subprocess.run(["icacls", str(path)], capture_output=True, text=True).stdout
    return [
        line.removeprefix(str(path)).strip().split(":(")[0].strip()
        for line in out.splitlines()
        if ":(" in line
    ]


def test_service_json_appears_last_holds_the_token_and_is_user_only(served, settings, tmp_path):
    config = settings.model_copy(update={"service_dir": tmp_path / "state"})
    svc = Service(config)
    assert state.read_info(config) is None

    svc.start()
    info = state.read_info(config)

    assert info is not None
    assert (info.port, info.token, info.service_id, info.pid) == (
        svc.port,
        svc.token,
        svc.service_id,
        os.getpid(),
    )
    assert Client(svc).call("GET", "/hello", token=info.token)[0] == 200
    target = state.info_path(config)
    if sys.platform == "win32":
        me = os.environ["USERNAME"].lower()
        for path in (target, target.parent):
            names = [n.lower().rsplit("\\", 1)[-1] for n in _icacls_names(path)]
            assert names == [me]
    else:
        assert target.stat().st_mode & 0o777 == 0o600
        assert target.parent.stat().st_mode & 0o777 == 0o700

    svc.stop()
    assert state.read_info(config) is None
    assert not target.exists()


def test_the_token_changes_on_every_start(served):
    first = served()
    token = first.token
    first.stop()
    assert served().token != token


def test_reads_do_not_wait_on_a_running_write_job(served):
    svc = served()
    c = Client(svc)
    started, release = threading.Event(), threading.Event()

    def slow(con):
        started.set()
        release.wait(60)
        return Done(None, changed=False)

    record = svc.jobs.submit("recompute", slow, reason="recompute")
    try:
        assert started.wait(10)
        t = time.monotonic()
        status, env = c.get(f"/readiness?as_of={AS_OF}")
        quick = time.monotonic() - t
        assert status == 200 and env.data.capabilities
        assert c.get(f"/run?as_of={AS_OF}")[0] == 200
        assert c.get("/hello")[0] == 200
        status, job = c.get(f"/jobs/{record.id}")
        assert job.data.state == "running"
        assert quick < 5
    finally:
        release.set()
    assert c.until_job_done(record.id).state == "done"


def test_a_question_with_no_answer_yet_returns_a_job_then_the_answer(served):
    svc = served()
    c = Client(svc)

    status, env = c.get(f"/track-record?as_of={AS_OF}")

    assert status == 202
    assert isinstance(env.data, Computing)
    assert c.until_job_done(env.data.job.id).state == "done"
    status, env = c.get(f"/track-record?as_of={AS_OF}")
    assert status == 200
    assert env.command == "track-record"


def test_a_changed_ledger_serves_the_last_answer_marked_stale_while_it_recomputes(served):
    svc = served()
    c = Client(svc)
    status, fresh = c.get("/run")
    assert status == 202
    c.until_job_done(fresh.data.job.id)
    status, before = c.get("/run")
    assert status == 200

    gate = threading.Event()

    def write(con):
        ingest_day(con, 9)
        return Done(None)

    def hold(con):
        gate.wait(60)
        return Done(None, changed=False)

    svc.jobs.submit("commit_upload", write, reason="upload")
    svc.jobs.submit("recompute", hold, reason="recompute")
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        status, env = c.get("/run")
        if status == 202:
            break
        time.sleep(0.05)
    try:
        assert status == 202
        assert isinstance(env.data, StaleAnswer)
        assert env.data.answer.data == before.data
    finally:
        gate.set()
    c.until_job_done(env.data.job.id)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        status, after = c.get("/run")
        if status == 200:
            break
        time.sleep(0.05)
    assert status == 200
    assert after.as_of > before.as_of


def test_an_upload_previews_then_commits_and_events_say_so(served):
    svc = served()
    c = Client(svc)
    status, env = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    assert status == 200
    preview = env.data
    assert preview.rows == 2 and not preview.blocked and not preview.already_loaded

    status, env = c.post("/uploads/commit", {"upload_id": preview.upload_id})
    assert status == 202
    assert c.until_job_done(env.data.id).state == "done"
    seen = c.events(0, 5).events
    kinds = [(e.kind, getattr(getattr(e, "job", None), "state", None)) for e in seen]
    assert ("job_changed", "queued") in kinds
    assert ("job_changed", "running") in kinds
    assert ("job_changed", "done") in kinds
    assert kinds[-1][0] == "ledger_changed"
    assert seen[-1].reason == "upload" and seen[-1].revision == 1
    assert [e.id for e in seen] == sorted(e.id for e in seen)

    cursor = c.events(0, 0).cursor
    status, env = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    assert env.data.already_loaded
    status, env = c.post("/uploads/commit", {"upload_id": preview.upload_id})
    done = c.until_job_done(env.data.id)
    assert done.say.code == "upload.skipped"
    assert [e.kind for e in c.events(cursor, 0).events if e.kind == "ledger_changed"] == []


def test_an_upload_can_arrive_as_bytes(served):
    svc = served()
    c = Client(svc)

    status, _, raw = c.call(
        "POST",
        "/uploads/preview?name=export.csv&platform=meta&known_at=2026-03-02",
        body=META.read_bytes(),
        content_type="application/octet-stream",
    )

    env = ANY.validate_json(raw)
    assert status == 200
    assert env.data.rows == 2 and env.data.file == "export.csv"
    assert str(env.data.known_at) == "2026-03-02"


def test_a_blocked_or_unknown_upload_cannot_be_committed_and_a_bad_file_is_refused(
    served, tmp_path
):
    svc = served()
    c = Client(svc)
    split = tmp_path / "split.csv"
    split.write_text(
        "Day,Campaign name,Audience,Impressions,Link clicks,Amount spent,Purchases\n"
        "2026-03-01,Spring,lookalike,1000,50,100,5\n"
        "2026-03-01,Spring,retarget,800,60,90,9\n",
        encoding="utf-8",
    )

    status, env = c.post("/uploads/preview", {"path": str(split), "platform": "meta"})
    assert status == 200 and env.data.blocked
    status, env = c.post("/uploads/commit", {"upload_id": env.data.upload_id})
    assert status == 409 and isinstance(env.data, Say)
    status, env = c.post("/uploads/commit", {"upload_id": "0" * 16})
    assert status == 409
    status, env = c.post("/uploads/preview", {"path": str(tmp_path / "missing.csv")})
    assert status == 400
    status, env = c.post("/uploads/preview", {"path": str(META), "platform": "nope"})
    assert status == 400


def test_decisions_are_recorded_in_order_and_twice_is_the_same_answer(served):
    svc = served()
    c = Client(svc)
    status, env = c.get(f"/run?as_of={AS_OF}")
    rec_id = env.data.recommendations[0].recommendation_id

    results = []

    def decide(verdict):
        results.append(c.post("/decision", {"id": rec_id, "verdict": verdict, "as_of": AS_OF}))

    threads = [threading.Thread(target=decide, args=("approved",)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert [s for s, _ in results] == [200] * 4
    assert {e.data.verdict for _, e in results} == {"approved"}
    status, env = c.get(f"/run?as_of={AS_OF}")
    assert {r.recommendation_id: r.verdict for r in env.data.recommendations}[rec_id] == "approved"
    status, env = c.post("/decision", {"id": "zzzz", "verdict": "rejected", "as_of": AS_OF})
    assert status == 404
    cursor = c.events(0, 0)
    assert any(e.kind == "ledger_changed" and e.reason == "decision" for e in cursor.events)


def test_every_route_answers_with_a_valid_envelope(served):
    svc = served()
    c = Client(svc)
    status, run = c.get(f"/run?as_of={AS_OF}")
    estimate = run.data.totals[0].number.estimate_id
    checked = {}
    for path in (
        "/hello",
        f"/run?as_of={AS_OF}",
        f"/readiness?as_of={AS_OF}",
        f"/why/{estimate}",
        "/jobs",
        "/events?after=0",
    ):
        status, env = c.get(path)
        assert status == 200, path
        checked[path] = env
    for path in (f"/recommendations?as_of={AS_OF}", f"/changes?as_of={AS_OF}"):
        status, env = c.get(path)
        assert status in (200, 202), path
        if status == 202:
            c.until_job_done(env.data.job.id)
            status, env = c.get(path)
        assert status == 200
        checked[path] = env
    assert checked[f"/why/{estimate}"].data.estimate_id.startswith(estimate)
    assert isinstance(checked["/jobs"].data, JobsPayload)
    assert c.get("/why/zzzz")[0] == 404
    assert c.get("/jobs/j999")[0] == 404
    assert c.get("/run?as_of=yesterday")[0] == 400


def test_the_answers_match_the_engine(served, settings):
    svc = served()
    c = Client(svc)
    _, env = c.get(f"/run?as_of={AS_OF}")
    ledger = engine_ledger(settings)
    try:
        expected = engine.answer_run(ledger, as_of=day(8))
    finally:
        ledger.close()
    assert env.model_dump_json() == expected.model_dump_json()


def test_the_service_stops_by_itself_when_idle(served, settings, tmp_path):
    svc = served(service_idle_seconds=0.6)

    assert svc.stopped.wait(20)
    assert state.read_info(svc.settings) is None


def test_a_running_job_keeps_the_service_from_idling(served):
    svc = served(service_idle_seconds=0.6)
    release = threading.Event()

    def hold(con):
        release.wait(60)
        return Done(None, changed=False)

    svc.jobs.submit("recompute", hold, reason="recompute")
    assert not svc.stopped.wait(2.0)
    release.set()
    assert svc.stopped.wait(20)


def test_shutdown_over_http_drains_the_queue_and_removes_the_file(served):
    svc = served()
    c = Client(svc)
    record = svc.jobs.submit("recompute", lambda con: Done(None), reason="recompute")

    status, _ = c.post("/shutdown", {})

    assert status == 202
    assert svc.stopped.wait(20)
    assert record.state == "done"
    assert state.read_info(svc.settings) is None


def _serve(settings_env: dict[str, str]) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", "adperf.cli", "serve"],
        env={**os.environ, **settings_env},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _adperf(settings_env: dict[str, str], *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "adperf.cli", *args],
        env={**os.environ, **settings_env},
        capture_output=True,
        text=True,
        timeout=60,
    )


def _wait_for_info(env_settings, proc, other_pid: int | None = None):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        assert proc.poll() is None, proc.stderr.read()
        info = state.read_info(env_settings)
        if info is not None and info.pid != other_pid:
            return info
        time.sleep(0.1)
    raise AssertionError("service.json never appeared")


def test_a_second_serve_refuses_a_stale_file_is_replaced_and_stop_cleans_up(settings, tmp_path):
    env = {
        "ADPERF_DATA_DIR": str(settings.data_dir),
        "ADPERF_SERVICE_DIR": str(tmp_path / "state"),
        "ADPERF_CONTACT": "test@example.com",
    }
    config = settings.model_copy(update={"service_dir": tmp_path / "state"})
    first = _serve(env)
    try:
        info = _wait_for_info(config, first)
        status = _adperf(env, "service", "status", "--json")
        assert status.returncode == 0
        assert json.loads(status.stdout)["data"]["service_id"] == info.service_id

        second = _adperf(env, "serve")
        assert second.returncode == 1
        assert f"pid {info.pid}" in second.stderr
        assert state.read_info(config) == info

        first.kill()
        first.wait(30)
        assert state.read_info(config) == info
        stale = _adperf(env, "service", "status")
        assert stale.returncode == 1 and "stale" in stale.stdout

        third = _serve(env)
        try:
            replaced = _wait_for_info(config, third, other_pid=info.pid)
            assert replaced.pid != info.pid and replaced.token != info.token
            stopped = _adperf(env, "service", "stop")
            assert stopped.returncode == 0 and "stopped" in stopped.stdout
            assert third.wait(30) == 0
            assert state.read_info(config) is None
            assert _adperf(env, "service", "stop").stdout.startswith("no service")
        finally:
            third.kill()
    finally:
        first.kill()
