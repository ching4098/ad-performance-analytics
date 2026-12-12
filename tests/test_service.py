from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
import typing
from datetime import date, timedelta
from pathlib import Path

import pytest
from pydantic import TypeAdapter
from typer.testing import CliRunner

from adperf import engine
from adperf.commands import app
from adperf.config import get_settings
from adperf.contract.types import (
    AnyEnvelope,
    Code,
    Computing,
    Empty,
    EventsPayload,
    Failed,
    HelloPayload,
    Job,
    JobsPayload,
    RefusalPayload,
    Say,
    StaleAnswer,
    UploadsPayload,
)
from adperf.errors import Refusal
from adperf.service import client as service_client
from adperf.service import jobs as jobs_module
from adperf.service import routes, state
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
        timeout: float = 60,
    ) -> tuple[int, dict[str, str], bytes]:
        sent = dict(headers or {})
        if token == "":
            token = self.svc.token
        if token is not None:
            sent["Authorization"] = f"Bearer {token}"
        if body is not None:
            sent["Content-Type"] = content_type or "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", self.svc.port, timeout=timeout)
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
    from adperf.ledger import Mode, open_ledger

    return open_ledger(settings, Mode.read).con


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


def test_a_finished_commit_carries_the_envelope_built_from_the_real_report(served):
    svc = served()
    c = Client(svc)
    _, env = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    _, env = c.post("/uploads/commit", {"upload_id": env.data.upload_id})

    done = c.until_job_done(env.data.id)

    assert done.result.command == "upload.commit"
    assert done.result.data.rows_written == 2
    assert not done.result.data.already_loaded
    assert done.result.data.say == done.say


def test_a_late_read_of_a_decision_shows_that_decision_not_a_later_one(served, monkeypatch):
    from adperf.service import jobs as jobs_module

    monkeypatch.setattr(routes, "DECISION_WAIT", 0.0)
    monkeypatch.setattr(jobs_module, "RESULT_TTL", 0.0)
    svc = served()
    c = Client(svc)
    _, env = c.get(f"/run?as_of={AS_OF}")
    rec_id = env.data.recommendations[0].recommendation_id

    _, first = c.post("/decision", {"id": rec_id, "verdict": "approved", "as_of": AS_OF})
    c.until_job_done(first.data.id)
    _, second = c.post("/decision", {"id": rec_id, "verdict": "rejected", "as_of": AS_OF})
    c.until_job_done(second.data.id)
    time.sleep(0.2)
    _, late = c.get(f"/jobs/{first.data.id}")

    assert late.data.result.data.verdict == "approved"
    assert late.data.result.as_of == day(8)


def test_a_finished_decision_carries_the_recommendation_as_recorded(served, monkeypatch):
    monkeypatch.setattr(routes, "DECISION_WAIT", 0.0)
    svc = served()
    c = Client(svc)
    _, env = c.get(f"/run?as_of={AS_OF}")
    rec = env.data.recommendations[0]

    status, env = c.post(
        "/decision", {"id": rec.recommendation_id[:6], "verdict": "approved", "as_of": AS_OF}
    )
    done = c.until_job_done(env.data.id)

    assert status == 202
    assert done.result.command == "decision"
    assert done.result.data.recommendation_id == rec.recommendation_id
    assert done.result.data.verdict == "approved"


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


def test_a_lossy_upload_commits_only_with_its_code_accepted(served):
    svc = served()
    c = Client(svc)
    status, env = c.post("/uploads/preview", {"path": str(META), "platform": "google_ads"})
    assert status == 200 and env.data.level == "block" and env.data.blocked
    upload_id = env.data.upload_id
    status, env = c.post("/uploads/commit", {"upload_id": upload_id})
    assert status == 409 and "measure_lost" in env.data.text
    status, env = c.post(
        "/uploads/commit", {"upload_id": upload_id, "accepted": ["negative_spend"]}
    )
    assert status == 409
    status, env = c.post("/uploads/commit", {"upload_id": upload_id, "accepted": ["measure_lost"]})
    assert status == 202
    assert c.until_job_done(env.data.id).state == "done"


@pytest.mark.parametrize(
    ("body", "kind", "status"),
    [
        (b"", "empty_file", 400),
        (bytes(range(256)) * 8, "binary_file", 400),
        (b"date,campaign_id,spend,impressions,clicks\n", "empty_file", 400),
        (b"\xef\xbb\xbf", "empty_file", 400),
    ],
)
def test_a_file_that_cannot_be_read_is_refused_with_a_typed_envelope(served, body, kind, status):
    c = Client(served())
    got, _, raw = c.call(
        "POST",
        "/uploads/preview?name=export.csv",
        body=body,
        content_type="application/octet-stream",
    )
    env = ANY.validate_json(raw)
    assert got == status and isinstance(env.data, RefusalPayload)
    assert env.data.kind == kind and env.data.field == "upload"
    assert env.data.code == f"input.{kind}" and env.data.next_steps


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
    assert sorted(e.data.outcome for _, e in results) == ["already_recorded"] * 3 + ["recorded"]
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


def test_the_uploads_route_lists_what_the_ledger_holds(served, settings):
    c = Client(served())
    status, env = c.get("/uploads")
    ledger = engine_ledger(settings)
    try:
        held = ledger.execute(
            "SELECT upload_id, source_file, platform, breakdown, known_at, rows "
            "FROM engine.uploads ORDER BY known_at, upload_id"
        ).fetchall()
    finally:
        ledger.close()

    assert status == 200
    assert isinstance(env.data, UploadsPayload)
    assert env.command == "uploads"
    assert held
    assert [
        (u.upload_id, u.file, u.platform, "+".join(u.breakdown), u.known_at, u.rows)
        for u in env.data.uploads
    ] == [tuple(row) for row in held]
    assert {tuple(u.breakdown) for u in env.data.uploads} == {(), ("device",)}
    assert env.as_of == max(u.known_at for u in env.data.uploads)


def test_the_uploads_route_as_of_a_day_lists_only_what_was_known_by_then(served):
    c = Client(served())
    _, everything = c.get("/uploads")

    status, early = c.get(f"/uploads?as_of={day(2).isoformat()}")

    assert status == 200 and early.as_of == day(2)
    assert early.data.uploads == [u for u in everything.data.uploads if u.known_at <= day(2)]
    assert 0 < len(early.data.uploads) < len(everything.data.uploads)
    assert c.get("/uploads?as_of=yesterday")[0] == 400


def test_the_uploads_route_serves_each_uploads_state(served, settings):
    ledger = engine_ledger(settings)
    try:
        listed = engine.uploads_view(ledger).data.uploads
        retracted = listed[-1].upload_id
        assert engine.retract_upload(ledger, retracted, today=day(9)) == "retracted"
    finally:
        ledger.close()

    status, env = Client(served()).get("/uploads")

    assert status == 200
    assert {u.upload_id: u.state for u in env.data.uploads} == {
        u.upload_id: "retracted" if u.upload_id == retracted else "live" for u in listed
    }
    assert all(u.state == "live" for u in listed)


def test_a_retracted_upload_is_live_in_the_uploads_route_as_of_a_day_before_the_retract(
    served, settings
):
    ledger = engine_ledger(settings)
    try:
        first = engine.uploads_view(ledger).data.uploads[0]
        engine.retract_upload(ledger, first.upload_id, today=day(9))
    finally:
        ledger.close()
    c = Client(served())

    def state_on(query: str) -> str:
        _, env = c.get(f"/uploads{query}")
        return next(u.state for u in env.data.uploads if u.upload_id == first.upload_id)

    assert state_on(f"?as_of={day(8).isoformat()}") == "live"
    assert state_on(f"?as_of={day(9).isoformat()}") == "retracted"
    assert state_on("") == "retracted"


def test_when_every_upload_is_retracted_the_routes_say_so_and_a_reupload_restores_it(
    served_empty,
):
    first_day = date.today()
    clock = [first_day]
    svc = served_empty(today=lambda: clock[0])
    c = Client(svc)
    _, previewed = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    upload_id = previewed.data.upload_id
    _, job = c.post("/uploads/commit", {"upload_id": upload_id})
    c.until_job_done(job.data.id)
    clock[0] = first_day + timedelta(days=2)
    writer = svc.ledger.cursor()
    try:
        engine.retract_upload(writer, upload_id, today=clock[0])
    finally:
        writer.close()

    status, home = c.get("/home")
    assert status == 200 and isinstance(home.data, Empty)
    assert home.data.reason.code == "all_retracted"
    assert home.data.reason.say.text.startswith("Every upload has been retracted")
    status, listed = c.get("/uploads")
    assert status == 200 and isinstance(listed.data, UploadsPayload)
    assert [(u.upload_id, u.state) for u in listed.data.uploads] == [(upload_id, "retracted")]
    _, earlier = c.get(f"/home?as_of={first_day.isoformat()}")
    assert not isinstance(earlier.data, Empty)

    cursor = c.events(0, 0).cursor
    _, again = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    assert not again.data.already_loaded
    _, job = c.post("/uploads/commit", {"upload_id": upload_id})
    done = c.until_job_done(job.data.id)

    assert done.state == "done"
    assert done.say.code == "upload.restored"
    assert (done.result.data.rows_written, done.result.data.restored) == (0, True)
    assert not done.result.data.already_loaded
    changed = [e for e in c.events(cursor, 0).events if e.kind == "ledger_changed"]
    assert [e.reason for e in changed if e.reason == "upload"] == ["upload"]
    _, home = c.get("/home")
    assert not isinstance(home.data, Empty)


def test_why_names_its_source_uploads_as_the_uploads_route_lists_them(served):
    c = Client(served())
    _, run = c.get(f"/run?as_of={AS_OF}")
    estimate = run.data.totals[0].number.estimate_id

    _, env = c.get(f"/why/{estimate}")
    _, listed = c.get("/uploads")

    by_id = {u.upload_id: u for u in listed.data.uploads}
    assert env.data.sources
    assert [s.upload_id for s in env.data.sources] == env.data.uploads
    assert all(s == by_id[s.upload_id] for s in env.data.sources)


def test_why_on_rows_without_an_upload_id_names_their_file_and_has_no_source_for_it(
    served, settings, tmp_path
):
    from datetime import date, timedelta

    from adperf.sources.base import get_source

    today = date.today()
    export = tmp_path / "legacy.csv"
    export.write_text(
        "date,campaign_id,campaign_name,impressions,clicks,spend,conversions\n"
        + "".join(
            f"{(today - timedelta(days=t)).isoformat()},legacy,Legacy,2000,100,10,5\n"
            for t in range(1, 10)
        ),
        encoding="utf-8",
    )
    source = get_source("upload_csv", file=str(export), platform="generic", settings=settings)
    ledger = engine_ledger(settings)
    try:
        (loaded,) = source.load(ledger, source.fetch(tmp_path / "landing"))
        est = next(
            e
            for e in engine.run(ledger, as_of=today).totals
            if e.finding.subject.entity.key == "legacy"
        )
    finally:
        ledger.close()
    legacy_file = loaded.file.name
    c = Client(served())

    status, env = c.get(f"/why/{est.estimate_id}")

    assert status == 200
    assert env.data.uploads == [legacy_file]
    assert env.data.sources == []


def _fresh(c: Client, path: str):
    status, env = c.get(path)
    if status == 202:
        c.until_job_done(env.data.job.id)
        status, env = c.get(path)
    assert status == 200, path
    return env.data


def _thirty_day_reasons(c: Client, as_of: str):
    data = _fresh(c, f"/campaigns/c1?as_of={as_of}")
    (thirty,) = [g for g in data.unavailable if g.analysis.params == "horizon=30"]
    return thirty.reasons


def test_the_30_day_forecasts_reason_carries_the_day_to_upload_again(served):
    c = Client(served())

    reason = _thirty_day_reasons(c, AS_OF)[0]

    (reminder,) = reason.reminders
    assert reminder.on > day(8)
    assert reason.next_steps[0].command.endswith(f"--known-at {reminder.on.isoformat()}")
    assert reminder.say.code == f"remind.{reason.code}"
    _, readiness = c.get(f"/readiness?as_of={AS_OF}")
    rows = {r.analysis.params: r.availability for r in readiness.data.capabilities}
    assert rows["horizon=30"].reasons[0].reminders == reason.reminders


def test_a_reminder_as_of_an_earlier_day_is_unchanged_by_later_uploads(served, settings):
    first = served()
    before = [r.reminders for r in _thirty_day_reasons(Client(first), AS_OF)]
    first.stop()
    ledger = engine_ledger(settings)
    try:
        for d in range(9, 13):
            ingest_day(ledger, d)
    finally:
        ledger.close()
    c = Client(served())

    after = [r.reminders for r in _thirty_day_reasons(c, AS_OF)]
    latest = _thirty_day_reasons(c, day(12).isoformat())[0].reminders

    assert before[0]
    assert after == before
    assert latest[0].on > before[0][0].on


def test_a_decision_can_be_undone_and_the_brief_lists_what_was_decided(served):
    c = Client(served())
    _, env = c.get(f"/run?as_of={AS_OF}")
    rec_id = env.data.recommendations[0].recommendation_id

    status, approved = c.post("/decision", {"id": rec_id, "verdict": "approved", "as_of": AS_OF})
    assert status == 200 and approved.data.verdict == "approved"
    brief = _fresh(c, f"/recommendations?as_of={AS_OF}")
    assert [(p.recommendation_id, p.verdict) for p in brief.decided] == [(rec_id, "approved")]
    assert rec_id not in {p.recommendation_id for p in brief.items}

    status, undone = c.post("/decision", {"id": rec_id, "verdict": "pending", "as_of": AS_OF})

    assert status == 200 and undone.data.verdict == "pending"
    _, env = c.get(f"/run?as_of={AS_OF}")
    assert {r.recommendation_id: r.verdict for r in env.data.recommendations}[rec_id] == "pending"
    brief = _fresh(c, f"/recommendations?as_of={AS_OF}")
    assert brief.decided == []
    assert rec_id in {p.recommendation_id for p in brief.items}
    assert c.post("/decision", {"id": rec_id, "verdict": "undo", "as_of": AS_OF})[0] == 400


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
        [sys.executable, "-m", "adperf.commands", "serve"],
        env={**os.environ, **settings_env},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _adperf(settings_env: dict[str, str], *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "adperf.commands", *args],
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


def _wait_until_listening(info, proc, wait: float = 60.0) -> None:
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        assert proc.poll() is None, proc.stderr.read()
        if state.pid_alive(info.pid):
            try:
                socket.create_connection(("127.0.0.1", info.port), timeout=1.0).close()
            except OSError:
                pass
            else:
                return
        time.sleep(0.1)
    raise AssertionError(f"service pid {info.pid} never accepted a connection on {info.port}")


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
        _wait_until_listening(info, first)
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
            _wait_until_listening(replaced, third)
            stopped = _adperf(env, "service", "stop")
            assert stopped.returncode == 0 and "stopped" in stopped.stdout
            assert third.wait(30) == 0
            assert state.read_info(config) is None
            assert _adperf(env, "service", "stop").stdout.startswith("no service")
        finally:
            third.kill()
    finally:
        first.kill()


def _service_env(settings, state_dir: Path) -> dict[str, str]:
    return {
        "ADPERF_DATA_DIR": str(settings.data_dir),
        "ADPERF_SERVICE_DIR": str(state_dir),
        "ADPERF_CONTACT": "test@example.com",
    }


def _stop_and_reap(env: dict[str, str], proc: subprocess.Popen) -> None:
    try:
        _adperf(env, "service", "stop")
        proc.wait(30)
    finally:
        proc.kill()


def test_a_start_that_fails_after_the_ledger_opens_exits_one_and_frees_the_ledger(
    settings, tmp_path
):
    blocker = tmp_path / "afile"
    blocker.write_text("x")
    broken = _service_env(settings, blocker / "sub")
    proc = _serve(broken)
    try:
        _, err = proc.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise AssertionError("serve kept running after it failed to start") from None
    assert proc.returncode == 1
    messages = [line for line in err.splitlines() if line.startswith("error:")]
    assert len(messages) == 1
    assert blocker.name in messages[0]
    assert "Traceback" not in err

    working = _service_env(settings, tmp_path / "state")
    second = _serve(working)
    try:
        _wait_for_info(settings.model_copy(update={"service_dir": tmp_path / "state"}), second)
    finally:
        _stop_and_reap(working, second)


def test_stop_returns_only_after_the_running_job_drained_and_the_service_closed(served):
    svc = served()
    started, release = threading.Event(), threading.Event()

    def slow(con):
        started.set()
        release.wait(60)
        return Done(None, changed=False)

    record = svc.jobs.submit("recompute", slow, reason="recompute")
    assert started.wait(10)
    threading.Timer(0.5, release.set).start()
    info = state.read_info(svc.settings)
    assert info is not None

    assert service_client.stop(svc.settings, info, wait=30)

    assert record.state == "done"
    assert svc.stopped.is_set()
    assert state.read_info(svc.settings) is None


def test_serve_can_start_again_the_moment_stop_returns_even_with_a_job_running(settings, tmp_path):
    ledger = engine_ledger(settings)
    for d in range(9):
        ingest_day(ledger, d)
    ledger.close()
    env = _service_env(settings, tmp_path / "state")
    config = settings.model_copy(update={"service_dir": tmp_path / "state"})
    first = _serve(env)
    second = None
    try:
        info = _wait_for_info(config, first)
        conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=60)
        conn.request(
            "GET",
            f"/track-record?as_of={AS_OF}",
            headers={"Authorization": f"Bearer {info.token}"},
        )
        assert conn.getresponse().status == 202
        conn.close()

        assert _adperf(env, "service", "stop").returncode == 0
        second = _serve(env)
        _wait_for_info(config, second, other_pid=info.pid)
    finally:
        first.kill()
        if second is not None:
            _stop_and_reap(env, second)


@pytest.mark.parametrize(
    ("method", "path", "content_type"),
    [
        ("POST", "/uploads/preview?known_at=bad", "application/octet-stream"),
        ("POST", "/run", "application/json"),
        ("POST", "/nowhere", "application/json"),
        ("POST", "/decision", "text/plain"),
        ("GET", "/hello", "application/json"),
    ],
)
def test_a_response_that_left_the_request_body_unread_does_not_corrupt_the_next_request(
    served, method, path, content_type
):
    svc = served()
    auth = {"Authorization": f"Bearer {svc.token}"}
    conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=10)
    try:
        conn.request(
            method,
            path,
            body=b"GET /nowhere HTTP/1.1\r\n\r\n",
            headers={**auth, "Content-Type": content_type},
        )
        first = conn.getresponse()
        first.read()
        conn.request("GET", "/hello", headers=auth)
        second = conn.getresponse()
        second.read()
        assert second.status == 200
    finally:
        conn.close()


@pytest.mark.parametrize("wait", ["nan", "inf", "-inf", "-1", "1e400", "abc"])
def test_a_wait_that_is_not_a_finite_non_negative_number_is_a_bad_request(served, wait):
    svc = served()

    status, _, _ = Client(svc).call("GET", f"/events?after=0&wait={wait}", timeout=5)

    assert status == 400


def test_a_failing_recompute_is_reported_not_retried_until_the_ledger_changes(served, monkeypatch):
    svc = served()
    c = Client(svc)
    calls: list[str] = []

    def failing(con, plan):
        calls.append(plan.question.identity)
        raise RuntimeError("the model broke")

    monkeypatch.setattr(engine, "answer", failing)
    status, env = c.get(f"/track-record?as_of={AS_OF}")
    assert status == 202
    assert c.until_job_done(env.data.job.id).state == "failed"

    for _ in range(3):
        status, env = c.get(f"/track-record?as_of={AS_OF}")
        assert status == 500
        assert isinstance(env.data, Failed)
        assert env.data.job.state == "failed"
        assert "the model broke" in env.data.say.text
    assert len(calls) == 1
    assert c.get(f"/run?as_of={AS_OF}")[0] == 200

    assert svc.jobs.submit("commit_upload", lambda con: Done(None), reason="upload").finished.wait(
        10
    )
    status, env = c.get(f"/track-record?as_of={AS_OF}")
    assert status == 202
    assert c.until_job_done(env.data.job.id).state == "failed"
    assert len(calls) == 2


@pytest.fixture
def script_state(settings, tmp_path, monkeypatch):
    monkeypatch.setenv("ADPERF_SERVICE_DIR", str(tmp_path / "state"))
    get_settings.cache_clear()
    return get_settings()


def _record(config, *, pid: int, port: int) -> None:
    state.write_info(
        config,
        state.ServiceInfo(
            pid=pid, port=port, token="t", service_id="s", engine="0", contract="1.4.0"
        ),
    )


def _dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


@pytest.fixture
def silent_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(8)
    yield sock.getsockname()[1]
    sock.close()


@pytest.fixture(
    params=[b"not http at all\r\n\r\n", b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}"]
)
def foreign_port(request):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(8)

    def serve() -> None:
        while True:
            try:
                peer, _ = sock.accept()
            except OSError:
                return
            peer.recv(4096)
            peer.sendall(request.param)
            peer.close()

    threading.Thread(target=serve, daemon=True).start()
    yield sock.getsockname()[1]
    sock.close()


@pytest.fixture
def short_waits(monkeypatch):
    monkeypatch.setattr(service_client, "PROBE_WAIT", 0.2)
    monkeypatch.setattr(service_client, "PATIENT_WAIT", 0.6)


def test_a_service_that_has_not_answered_yet_is_silent_and_its_file_is_kept(
    script_state, silent_port, short_waits
):
    _record(script_state, pid=os.getpid(), port=silent_port)
    runner = CliRunner()

    status = runner.invoke(app, ["service", "status"])
    stop = runner.invoke(app, ["service", "stop"])

    assert status.exit_code == 1
    assert "running but has not answered yet" in status.stdout
    assert "stale" not in status.stdout and "busy" not in status.stdout
    assert "waiting for the service (up to 1 s)" in status.stderr
    assert stop.exit_code == 1
    assert "running but has not answered yet" in stop.stderr
    assert "waiting for the service" in stop.stderr
    assert state.read_info(script_state) is not None


def test_a_service_that_answers_after_the_first_wait_is_waited_for(
    script_state, short_waits, monkeypatch
):
    monkeypatch.setattr(service_client, "PATIENT_WAIT", 10.0)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(8)
    body = json.dumps(
        {
            "contract": "1.4.0",
            "command": "hello",
            "as_of": "2026-01-01",
            "data": {"contract": "1.4.0", "engine": "0", "service_id": "late"},
        }
    ).encode()

    def answer_late(peer: socket.socket) -> None:
        try:
            peer.recv(4096)
            time.sleep(0.5)
            head = "\r\n".join(["HTTP/1.1 200 OK", f"Content-Length: {len(body)}", "", ""])
            peer.sendall(head.encode() + body)
        except OSError:
            pass
        finally:
            peer.close()

    def accept_all() -> None:
        while True:
            try:
                peer, _ = sock.accept()
            except OSError:
                return
            threading.Thread(target=answer_late, args=(peer,), daemon=True).start()

    threading.Thread(target=accept_all, daemon=True).start()
    _record(script_state, pid=os.getpid(), port=sock.getsockname()[1])

    status = CliRunner().invoke(app, ["service", "status", "--json"])
    sock.close()

    assert status.exit_code == 0, status.output
    assert json.loads(status.stdout)["data"]["service_id"] == "late"


def test_the_verdicts_and_wait_match_the_shared_probe_contract():
    shared = json.loads(
        (Path(__file__).resolve().parents[1] / "docs/contract/service-probe.json").read_text(
            encoding="utf-8"
        )
    )

    assert set(shared["verdicts"]) == set(typing.get_args(service_client.Verdict))
    assert shared["probe_wait_secs"] == service_client.PROBE_WAIT


def test_a_live_service_answers_status_and_stop_without_a_waiting_notice(
    script_state, served, short_waits
):
    served()
    info = state.read_info(script_state)
    runner = CliRunner()

    status = runner.invoke(app, ["service", "status", "--json"])
    stop = runner.invoke(app, ["service", "stop"])

    assert status.exit_code == 0
    assert json.loads(status.stdout)["data"]["service_id"] == info.service_id
    assert "waiting" not in status.stderr
    assert stop.exit_code == 0 and "stopped" in stop.stdout
    assert "waiting" not in stop.stderr
    assert state.read_info(script_state) is None


def test_a_served_command_falls_back_to_local_when_the_service_never_answers(
    script_state, silent_port, short_waits
):
    _record(script_state, pid=os.getpid(), port=silent_port)
    started = time.monotonic()

    result = CliRunner().invoke(app, ["brief"])

    assert time.monotonic() - started < 10
    assert "timed out" not in result.output
    assert "Nothing has been uploaded yet" in result.output
    assert state.read_info(script_state) is not None


def test_choose_falls_back_to_local_for_a_dead_pid(script_state, silent_port):
    from adperf import backend

    _record(script_state, pid=_dead_pid(), port=silent_port)

    assert isinstance(backend.choose(), backend.Local)


def test_a_file_whose_process_is_gone_is_stale_even_if_something_holds_the_port(
    script_state, silent_port
):
    _record(script_state, pid=_dead_pid(), port=silent_port)

    status = CliRunner().invoke(app, ["service", "status"])
    stop = CliRunner().invoke(app, ["service", "stop"])

    assert status.exit_code == 1 and "stale" in status.stdout
    assert stop.exit_code == 0 and "stale" in stop.stdout
    assert state.read_info(script_state) is None


def test_a_refused_port_is_stale(script_state):
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    _record(script_state, pid=os.getpid(), port=port)

    status = CliRunner().invoke(app, ["service", "status"])
    stop = CliRunner().invoke(app, ["service", "stop"])

    assert status.exit_code == 1 and "stale" in status.stdout
    assert stop.exit_code == 0 and "stale" in stop.stdout
    assert state.read_info(script_state) is None


def test_a_foreign_server_on_the_port_is_reported_stale_without_a_traceback(
    script_state, foreign_port
):
    _record(script_state, pid=os.getpid(), port=foreign_port)

    status = CliRunner().invoke(app, ["service", "status"])
    stop = CliRunner().invoke(app, ["service", "stop"])

    assert status.exit_code == 1 and "stale" in status.stdout
    assert status.exception is None or isinstance(status.exception, SystemExit)
    assert stop.exit_code == 0 and "stale" in stop.stdout
    assert state.read_info(script_state) is None


INFO = {"pid": 1, "port": 1, "token": "t", "service_id": "s", "engine": "0", "contract": "1"}


@pytest.mark.parametrize(
    "written",
    [
        b"",
        bytes(range(256)),
        b'{"pid": "\xff"}',
        b"[1, 2, 3]",
        b'{"pid": 1}',
        json.dumps({**INFO, "pid": 2**40}).encode(),
        json.dumps({**INFO, "port": 70000}).encode(),
    ],
)
def test_a_damaged_service_file_is_refused_not_read_as_no_service(script_state, written):
    path = state.info_path(script_state)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(written)

    with pytest.raises(Refusal) as refused:
        state.read_info(script_state)
    status = CliRunner().invoke(app, ["service", "status"])
    brief = CliRunner().invoke(app, ["brief"])
    kept = path.read_bytes()
    stop = CliRunner().invoke(app, ["service", "stop"])

    assert refused.value.code == Code.service_state_corrupt
    assert refused.value.say.code == "env.service_state_corrupt"
    for result in (status, brief):
        assert result.exit_code == 1, result.output
        assert result.exception is None or isinstance(result.exception, SystemExit)
        assert "The service file is damaged." in result.output
    assert kept == written
    assert stop.exit_code == 0, stop.output
    assert "removed a damaged service file" in stop.stdout
    assert "A service may still be running" in stop.stdout
    assert not path.exists()
    assert state.read_info(script_state) is None


def test_stop_keeps_a_service_file_it_could_not_read_this_time(script_state, monkeypatch):
    _record(script_state, pid=os.getpid(), port=1)
    path = state.info_path(script_state)
    written = path.read_bytes()
    read = Path.read_bytes

    def locked(self: Path) -> bytes:
        if self == path:
            raise PermissionError(13, "in use by another process", str(self))
        return read(self)

    monkeypatch.setattr(Path, "read_bytes", locked)

    stop = CliRunner().invoke(app, ["service", "stop"])

    monkeypatch.undo()
    assert stop.exit_code == 1, stop.output
    assert stop.exception is None or isinstance(stop.exception, SystemExit)
    assert "it is not readable" in stop.output
    assert "removed" not in stop.output
    assert path.read_bytes() == written


def test_stop_reports_a_damaged_service_file_it_cannot_remove(script_state):
    path = state.info_path(script_state)
    path.mkdir(parents=True)

    stop = CliRunner().invoke(app, ["service", "stop"])

    assert stop.exit_code == 1, stop.output
    assert stop.exception is None or isinstance(stop.exception, SystemExit)
    assert "The service file is damaged." in stop.output
    assert path.is_dir()


def test_the_service_file_is_on_disk_before_it_replaces_the_old_one(script_state, monkeypatch):
    events: list[tuple[str, int]] = []
    sync, replace = os.fsync, os.replace

    def fsync(fd: int) -> None:
        events.append(("fsync", os.fstat(fd).st_size))
        sync(fd)

    def swap(source, target) -> None:
        events.append(("replace", Path(source).stat().st_size))
        replace(source, target)

    monkeypatch.setattr(state.os, "fsync", fsync)
    monkeypatch.setattr(state.os, "replace", swap)

    _record(script_state, pid=os.getpid(), port=1)

    written = state.info_path(script_state).stat().st_size
    assert events == [("fsync", written), ("replace", written)]


def test_stop_reports_a_service_file_damaged_while_it_waits_as_one_error_line(
    script_state, served, short_waits, monkeypatch
):
    served()
    read = state.read_info
    calls = iter(range(1_000_000))

    def damaged_after_the_first_read(settings):
        if next(calls) == 0:
            return read(settings)
        raise Refusal(Code.service_state_corrupt, "service.json exists but it is not readable.")

    monkeypatch.setattr(state, "read_info", damaged_after_the_first_read)

    stop = CliRunner().invoke(app, ["service", "stop"])

    assert stop.exit_code == 1, stop.output
    assert stop.exception is None or isinstance(stop.exception, SystemExit)
    assert "error: " in stop.stderr
    assert "The service file is damaged." in stop.stderr


def test_a_missing_service_file_still_means_no_service(script_state):
    assert state.read_info(script_state) is None
    status = CliRunner().invoke(app, ["service", "status"])
    assert (status.exit_code, status.stdout.strip()) == (1, "no service is running")


def test_a_service_does_not_remove_a_damaged_file_it_did_not_write(script_state):
    path = state.info_path(script_state)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"not json")

    state.remove_info(script_state, "s")

    assert path.read_bytes() == b"not json"


def test_unauthenticated_traffic_does_not_keep_the_service_awake(served):
    svc = served(service_idle_seconds=1.0)
    c = Client(svc)
    started = time.monotonic()
    while not svc.stopped.is_set() and time.monotonic() - started < 8:
        try:
            c.call("GET", "/hello", token="wrong", timeout=5)
        except OSError:
            break
        time.sleep(0.1)

    assert svc.stopped.wait(10)
    assert time.monotonic() - started < 8


def test_the_idle_clock_restarts_when_a_job_finishes(served):
    svc = served(service_idle_seconds=1.2)
    release = threading.Event()

    def hold(con):
        release.wait(60)
        return Done(None, changed=False)

    svc.jobs.submit("recompute", hold, reason="recompute")
    time.sleep(2.0)
    assert not svc.stopped.is_set()

    release.set()

    assert not svc.stopped.wait(0.6)
    assert svc.stopped.wait(20)


_BAD_NAMES = ["bad%00name.csv", "..", "."] + (["a%3Cb.csv"] if sys.platform == "win32" else [])


@pytest.mark.parametrize("name", _BAD_NAMES)
def test_an_upload_name_the_os_rejects_is_a_bad_request(served, name):
    svc = served()

    status, _, _ = Client(svc).call(
        "POST",
        f"/uploads/preview?name={name}&platform=meta",
        body=META.read_bytes(),
        content_type="application/octet-stream",
    )

    assert status == 400


def test_a_decision_that_fails_for_another_reason_is_a_500_with_the_reason(served, monkeypatch):
    svc = served()

    def broken(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(engine, "decide", broken)
    status, env = Client(svc).post("/decision", {"id": "abcd", "verdict": "approved"})

    assert status == 500
    assert isinstance(env.data, Say) and "disk full" in env.data.text


def test_serve_shows_a_ledger_error_that_is_not_a_lock_as_it_is(settings, tmp_path):
    settings.ledger.mkdir(parents=True)

    result = _adperf(_service_env(settings, tmp_path / "state"), "serve")

    assert result.returncode == 1
    assert "in use" not in result.stderr
    assert "Traceback" not in result.stderr


def test_product_commands_name_the_stop_command_when_the_service_holds_the_ledger(
    settings, tmp_path
):
    env = _service_env(settings, tmp_path / "state")
    config = settings.model_copy(update={"service_dir": tmp_path / "state"})
    proc = _serve(env)
    try:
        _wait_for_info(config, proc)
        mapping = Path(__file__).parents[1] / "src" / "adperf" / "mappings" / "meta.yaml"
        result = _adperf(env, "ingest", "upload", str(META), "--mapping", str(mapping))
    finally:
        _stop_and_reap(env, proc)

    assert result.returncode == 1
    assert "adperf service stop" in result.stderr
    assert "Traceback" not in result.stderr
    assert len([line for line in result.stderr.splitlines() if line.strip()]) == 1


TRAFFIC = ["/run", f"/run?as_of={AS_OF}", "/readiness", "/jobs", "/events?after=0&wait=5"]


class Traffic:
    def __init__(self, port: int, token: str, clients: int = 10) -> None:
        self.port, self.token = port, token
        self.over = threading.Event()
        self.threads = [
            threading.Thread(target=self._poll, args=(TRAFFIC[i % len(TRAFFIC)],), daemon=True)
            for i in range(clients)
        ]

    def _poll(self, path: str) -> None:
        conn: http.client.HTTPConnection | None = None
        while not self.over.is_set():
            try:
                if conn is None:
                    conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=0.5)
                    conn.connect()
                    conn.sock.settimeout(8)
                conn.request("GET", path, headers={"Authorization": f"Bearer {self.token}"})
                conn.getresponse().read()
            except ConnectionRefusedError:
                return
            except (OSError, http.client.HTTPException):
                if conn is not None:
                    conn.close()
                conn = None
                time.sleep(0.01)

    def __enter__(self) -> Traffic:
        for t in self.threads:
            t.start()
        time.sleep(0.4)
        return self

    def __exit__(self, *exc: object) -> None:
        self.over.set()
        for t in self.threads:
            t.join(15)


def test_stopping_under_traffic_always_releases_the_ledger_and_removes_the_file(served, settings):
    for _ in range(8):
        svc = served()
        long_poll = threading.Thread(
            target=Client(svc).events, kwargs={"after": 10**6, "wait": 25.0}, daemon=True
        )
        with Traffic(svc.port, svc.token):
            long_poll.start()
            time.sleep(0.2)
            began = time.monotonic()
            svc.stop()
            took = time.monotonic() - began

        assert svc.stopped.is_set()
        assert took < 8
        long_poll.join(5)
        assert not long_poll.is_alive()
        assert state.read_info(svc.settings) is None
        engine_ledger(settings).close()


def test_a_request_on_an_open_connection_while_stopping_is_told_the_service_is_stopping(served):
    svc = served()
    started, release = threading.Event(), threading.Event()

    def slow(con):
        started.set()
        release.wait(60)
        return Done(None, changed=False)

    svc.jobs.submit("recompute", slow, reason="recompute")
    assert started.wait(10)
    headers = {"Authorization": f"Bearer {svc.token}"}
    conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=30)
    conn.request("GET", "/hello", headers=headers)
    assert conn.getresponse().read()
    stopper = threading.Thread(target=svc.stop)
    stopper.start()
    try:
        time.sleep(0.5)
        conn.request("GET", "/run", headers=headers)
        response = conn.getresponse()
        body = ANY.validate_json(response.read())
    finally:
        release.set()
        stopper.join(30)
        conn.close()
    assert response.status == 503
    assert body.data.code == "service.stopping"
    assert svc.stopped.is_set()


def test_serve_stops_cleanly_and_frees_the_ledger_every_time_under_traffic(settings, tmp_path):
    ledger = engine_ledger(settings)
    for d in range(9):
        ingest_day(ledger, d)
    ledger.close()
    env = _service_env(settings, tmp_path / "state")
    config = settings.model_copy(update={"service_dir": tmp_path / "state"})
    other_pid = None
    for _ in range(4):
        proc = _serve(env)
        try:
            info = _wait_for_info(config, proc, other_pid=other_pid)
            with Traffic(info.port, info.token):
                done = _adperf(env, "service", "stop")
            assert done.returncode == 0, done.stdout + done.stderr
            assert proc.wait(30) == 0
            assert state.read_info(config) is None
            other_pid = info.pid
        finally:
            proc.kill()


def test_a_read_that_outlasts_the_drain_is_interrupted_and_the_ledger_still_closes(
    served, settings, monkeypatch
):
    from adperf.service import app as service_app
    from adperf.service.routes import Refusal

    monkeypatch.setattr(service_app, "DRAIN_SECONDS", 0.3)
    svc = served()
    outcome: list[BaseException | None] = []
    reading = threading.Event()

    def slow_read() -> None:
        try:
            with svc.working(), svc.reader() as cur:
                reading.set()
                cur.execute(
                    "SELECT sum(a.range * b.range) FROM range(100000000) a, range(100000000) b"
                ).fetchall()
            outcome.append(None)
        except BaseException as exc:
            outcome.append(exc)

    worker = threading.Thread(target=slow_read, daemon=True)
    worker.start()
    assert reading.wait(10)
    time.sleep(0.2)

    began = time.monotonic()
    svc.stop()

    assert time.monotonic() - began < 8
    worker.join(10)
    assert not worker.is_alive()
    assert len(outcome) == 1
    assert isinstance(outcome[0], Refusal)
    assert outcome[0].status == 503
    assert svc.stopped.is_set()
    assert state.read_info(svc.settings) is None
    engine_ledger(settings).close()


def test_a_handler_that_starts_new_queries_after_the_drain_cannot_stop_the_ledger_closing(
    served, monkeypatch, caplog
):
    from adperf.service import app as service_app
    from adperf.service.routes import Refusal

    monkeypatch.setattr(service_app, "DRAIN_SECONDS", 0.3)
    monkeypatch.setattr(service_app, "INTERRUPT_SECONDS", 0.5)
    svc = served()
    outcome: list[BaseException | None] = []
    reading = threading.Event()

    def between_queries() -> None:
        try:
            with svc.working(), svc.reader() as cur:
                reading.set()
                time.sleep(0.45)
                for _ in range(30):
                    cur.execute(
                        "SELECT sum(a.range * b.range) FROM range(30000000) a, range(5) b"
                    ).fetchall()
            outcome.append(None)
        except BaseException as exc:
            outcome.append(exc)

    worker = threading.Thread(target=between_queries, daemon=True)
    worker.start()
    assert reading.wait(10)

    with caplog.at_level("ERROR", logger="adperf.service"):
        svc.stop()

    worker.join(10)
    assert not worker.is_alive()
    assert "did not close cleanly" not in caplog.text
    assert len(outcome) == 1
    assert isinstance(outcome[0], Refusal)
    assert outcome[0].status == 503


def test_a_request_that_reaches_a_stopped_job_queue_is_told_the_service_is_stopping(served):
    svc = served()
    c = Client(svc)
    svc.jobs.stop()

    status, env = c.get("/changes")

    assert status == 503
    assert env.data.code == "service.stopping"


def _finish_one_recompute(c: Client) -> str:
    status, env = c.get(f"/track-record?as_of={AS_OF}")
    assert status == 202
    c.until_job_done(env.data.job.id)
    return env.data.job.id


def test_a_finished_job_keeps_its_result_for_every_reader_until_the_ttl(served, monkeypatch):
    monkeypatch.setattr(jobs_module, "RESULT_TTL", 30.0)
    c = Client(served())

    job_id = _finish_one_recompute(c)

    for _ in range(2):
        _, env = c.get(f"/jobs/{job_id}")
        assert env.data.result.command == "track-record"


def test_a_finished_job_drops_its_result_after_the_ttl_and_keeps_its_record(served, monkeypatch):
    monkeypatch.setattr(jobs_module, "RESULT_TTL", 0.2)
    svc = served()
    c = Client(svc)

    job_id = _finish_one_recompute(c)
    deadline = time.monotonic() + 10
    while svc.jobs.get(job_id).value is not None and time.monotonic() < deadline:
        time.sleep(0.05)

    status, env = c.get(f"/jobs/{job_id}")
    assert status == 200
    assert type(env.data) is Job
    assert (env.data.id, env.data.kind, env.data.state) == (job_id, "recompute", "done")
    assert [j.id for j in svc.jobs.listing()] == [job_id]


@pytest.fixture
def served_empty(settings, tmp_path):
    started: list[Service] = []

    def start(**kwargs) -> Service:
        svc = Service(settings.model_copy(update={"service_dir": tmp_path / "state"}), **kwargs)
        svc.start()
        started.append(svc)
        return svc

    yield start
    for svc in started:
        svc.stop()


@pytest.mark.parametrize(
    "path",
    [
        "/run",
        "/home",
        "/recommendations",
        "/changes",
        "/track-record",
        "/readiness",
        "/uploads",
        "/campaigns/c1",
        "/segments/c1",
    ],
)
def test_an_empty_ledger_answers_every_route_with_a_typed_no_uploads_state(served_empty, path):
    c = Client(served_empty())
    status, env = c.get(path)
    assert status == 200
    assert isinstance(env.data, Empty)
    assert env.data.reason.code == "no_uploads"
    assert env.data.reason.say.text.startswith("Nothing has been uploaded yet")
    assert [s.label for s in env.data.reason.next_steps] == ["Choose an export"]


def test_the_empty_state_ends_once_something_is_uploaded(served_empty):
    c = Client(served_empty())
    assert isinstance(c.get("/home")[1].data, Empty)
    _, previewed = c.post("/uploads/preview", {"path": str(META), "platform": "auto"})
    assert previewed.data.platform == "meta" and previewed.data.platform_detected
    assert [p.key for p in previewed.data.platform_choices][-1] == "generic"
    _, job = c.post("/uploads/commit", {"upload_id": previewed.data.upload_id})
    c.until_job_done(job.data.id)
    _, env = c.get("/home")
    assert not isinstance(env.data, Empty)


def test_the_raw_upload_route_defaults_to_auto_and_the_fallback_is_not_called_detected(
    served_empty, tmp_path
):
    c = Client(served_empty())
    for platform, name in (("", "meta_export.csv"), ("&platform=auto", "meta_export.csv")):
        status, _, raw = c.call(
            "POST",
            f"/uploads/preview?name={name}&known_at=2026-03-02{platform}",
            body=META.read_bytes(),
            content_type="application/octet-stream",
        )
        env = ANY.validate_json(raw)
        assert status == 200
        assert env.data.platform == "meta" and env.data.platform_detected

    tiktok = tmp_path / "tt.csv"
    tiktok.write_text(
        "Day,Campaign name,Total complete payment value,Clicks (Destination),Cost\n"
        "2026-03-01,a,1,1,1\n",
        encoding="utf-8",
    )
    _, env = c.post("/uploads/preview", {"path": str(tiktok)})
    assert env.data.platform == "generic" and not env.data.platform_detected


def _refusal(c: Client, path: str, status: int, kind: str, field: str) -> RefusalPayload:
    got, env = c.get(path)
    assert got == status
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == (kind, field)
    return env.data


@pytest.mark.parametrize(
    ("path", "kind", "field"),
    [
        ("/run?as_of=20260302", "bad_day", "as_of"),
        ("/readiness?as_of=2026-W10-1", "bad_day", "as_of"),
        ("/track-record?as_of=2099-01-01", "future_day", "as_of"),
        ("/campaigns/x?as_of=2099-01-01", "future_day", "as_of"),
        ("/segments/x?as_of=0001-01-01", "bad_day", "as_of"),
        ("/run?show=-1", "out_of_range", "show"),
        ("/run?show=+1", "bad_number", "show"),
        ("/recommendations?limit=0", "out_of_range", "limit"),
        ("/home?offset=-1", "out_of_range", "offset"),
        ("/events?after=%D9%A3", "bad_number", "after"),
        ("/events?wait=nan", "bad_number", "wait"),
        ("/changes?since=2026-02-31", "bad_day", "since"),
        ("/jobs/a%20b", "bad_id", "id"),
        ("/run?show=" + "9" * 4400, "out_of_range", "show"),
        ("/run?as_of=nope&as_of=2026-03-02", "bad_body", "as_of"),
        ("/run?as_of=2026-03-02&as_of=nope", "bad_body", "as_of"),
        ("/changes?since=2026-03-01&since=2026-03-01", "bad_body", "since"),
        ("/events?after=0&after=1", "bad_body", "after"),
    ],
)
def test_a_bad_value_gets_one_typed_refusal_before_any_work(served, path, kind, field):
    svc = served()

    _refusal(Client(svc), path, 400, kind, field)

    assert svc.jobs.listing() == []


def test_a_since_after_the_day_answered_is_refused_and_queues_no_job(served):
    svc = served()
    c = Client(svc)

    refused = _refusal(c, "/changes?since=2027-01-01", 400, "since_after_answer", "since")
    assert "2027-01-01" in refused.text
    _refusal(c, f"/changes?as_of={AS_OF}&since=2026-03-01", 400, "since_after_answer", "since")

    assert svc.jobs.listing() == []


def test_a_since_on_or_before_the_day_answered_is_accepted(served):
    svc = served()

    status, _ = Client(svc).get(f"/changes?as_of={AS_OF}&since={AS_OF}")

    assert status in (200, 202)


def test_a_day_up_to_tomorrow_is_accepted_by_the_clock_the_service_was_given(
    served, settings, tmp_path
):
    svc = Service(
        settings.model_copy(update={"service_dir": tmp_path / "state"}),
        today=lambda: day(8),
    )
    svc.start()
    try:
        c = Client(svc)
        assert c.get(f"/readiness?as_of={day(9).isoformat()}")[0] in (200, 202)
        _refusal(c, f"/readiness?as_of={day(10).isoformat()}", 400, "future_day", "as_of")
    finally:
        svc.stop()


def test_a_parameter_the_route_does_not_take_is_ignored_however_often_it_is_given(served):
    svc = served()
    c = Client(svc)

    assert c.get("/hello?z=1&z=2")[0] == 200
    assert c.get("/readiness?z=1&z=2&as_of=" + day(8).isoformat())[0] in (200, 202)


def test_an_upload_without_a_known_at_is_known_on_the_day_the_service_was_given(
    served_empty, tmp_path
):
    svc = served_empty(today=lambda: day(8))
    c = Client(svc)

    status, env = c.post("/uploads/preview", {"path": str(META), "platform": "meta"})
    assert (status, env.data.known_at) == (200, day(8))
    status, _, raw = c.call(
        "POST",
        "/uploads/preview?name=export.csv&platform=meta",
        body=META.read_bytes(),
        content_type="application/octet-stream",
    )
    assert (status, ANY.validate_json(raw).data.known_at) == (200, day(8))


def test_an_upload_dated_after_the_service_clock_is_blocked_by_that_clock(served_empty):
    svc = served_empty(today=lambda: date(2024, 1, 10))

    status, env = Client(svc).post("/uploads/preview", {"path": str(META), "platform": "meta"})

    assert status == 200
    assert "future_rows" in [issue.code for issue in env.data.quality]
    assert env.data.level == "block"


def test_an_upload_with_a_dimension_named_twice_or_a_non_ascii_currency_is_refused(served_empty):
    c = Client(served_empty())
    for query, field in (
        ("dimension=device=Device&dimension=device=Platform", "dimension"),
        ("currency=u%C5%BFd", "currency"),
        ("platform=meta&platform=meta", "platform"),
    ):
        status, _, raw = c.call(
            "POST",
            f"/uploads/preview?name=export.csv&{query}",
            body=META.read_bytes(),
            content_type="application/octet-stream",
        )
        env = ANY.validate_json(raw)
        assert status == 400
        assert isinstance(env.data, RefusalPayload) and env.data.field == field


@pytest.mark.parametrize(
    ("payload", "kind", "field"),
    [
        ({"id": "a b", "verdict": "approved"}, "bad_id", "id"),
        ({"id": "abc", "verdict": "maybe"}, "bad_choice", "verdict"),
        ({"id": "abc", "verdict": "approved", "note": "x" * 501}, "bad_text", "note"),
        ({"id": "abc", "verdict": "approved", "as_of": "2099-01-01"}, "future_day", "as_of"),
        ({"verdict": "approved"}, "bad_body", "id"),
        ({"id": "abc", "verdict": "approved", "note": None}, "bad_body", "note"),
        ({"id": "abc", "verdict": "approved", "as_of": None}, "bad_body", "as_of"),
    ],
)
def test_a_decision_with_a_bad_value_is_refused_with_its_field(served, payload, kind, field):
    svc = served()

    status, env = Client(svc).post("/decision", payload)

    assert status == 400
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == (kind, field)
    assert svc.jobs.listing() == []


@pytest.mark.parametrize("field", ["known_at", "currency"])
def test_a_preview_refuses_null_where_a_value_may_only_be_left_out(served, field):
    svc = served()

    status, env = Client(svc).post("/uploads/preview", {"path": str(META), field: None})

    assert status == 400
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == ("bad_body", field)


@pytest.mark.parametrize(
    ("dimensions", "kind"),
    [
        ({"a" * 41: "Device"}, "bad_text"),
        ({"device name": "Device"}, "bad_text"),
        ({"device": "D" * 201}, "bad_text"),
        ({"device": "Dev\tice"}, "bad_text"),
    ],
)
def test_a_preview_refuses_a_breakdown_outside_the_schema_limits(served, dimensions, kind):
    svc = served()

    status, env = Client(svc).post(
        "/uploads/preview", {"path": str(META), "platform": "meta", "dimensions": dimensions}
    )

    assert status == 400
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == (kind, "dimensions")


@pytest.mark.parametrize("path", ["/campaigns/c1/", "/segments/c1/", "/why/c1/", "/jobs/j1/"])
def test_a_trailing_slash_is_part_of_the_id_and_refused(served, path):
    svc = served()

    status, _, raw = Client(svc).call("GET", path)

    env = ANY.validate_json(raw)
    assert status == 400
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == ("bad_id", "id")


def test_a_decision_on_no_recommendation_is_an_unknown_recommendation(served):
    svc = served()

    status, env = Client(svc).post("/decision", {"id": "ffff", "verdict": "approved"})

    assert status == 404
    assert isinstance(env.data, RefusalPayload)
    assert (env.data.kind, env.data.field) == ("unknown_recommendation", "id")
