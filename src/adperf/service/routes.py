from __future__ import annotations

import math
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypeVar
from urllib.parse import parse_qs

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from adperf import __version__, engine, errors
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnyEnvelope,
    Code,
    Computing,
    Empty,
    Envelope,
    EventsPayload,
    Failed,
    FinishedJob,
    HelloPayload,
    Job,
    JobsPayload,
    Say,
    StaleAnswer,
    UploadCommitted,
)
from adperf.inputs.limits import MAX_UPLOAD
from adperf.platforms import AUTO

from . import say
from .jobs import Done

if TYPE_CHECKING:
    import duckdb

    from .app import Service

MAX_BODY = 1024 * 1024
DECISION_WAIT = 2.0


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


M = TypeVar("M", bound=Body)


class Refusal(Exception):
    def __init__(self, status: int, code: str, text: str) -> None:
        super().__init__(text)
        self.status = status
        self.say = say.refusal(code, text)


@dataclass(frozen=True)
class Request:
    query: dict[str, list[str]]
    arg: str | None
    content_type: str
    body: Callable[[], bytes]

    def one(self, name: str) -> str | None:
        values = self.query.get(name)
        return values[-1] if values else None

    def day(self, name: str) -> date | None:
        raw = self.one(name)
        if raw is None:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            raise Refusal(400, "bad_date", f"{name} must be a day like 2026-03-02") from None

    def number(self, name: str, default: int) -> int:
        raw = self.one(name)
        try:
            return default if raw is None else int(raw)
        except ValueError:
            raise Refusal(400, "bad_number", f"{name} must be a whole number") from None

    def seconds(self, name: str) -> float:
        raw = self.one(name)
        try:
            value = 0.0 if raw is None else float(raw)
        except ValueError:
            value = math.nan
        if not math.isfinite(value) or value < 0:
            raise Refusal(400, "bad_number", f"{name} must be a number of seconds, 0 or more")
        return value

    def json(self, model: type[M]) -> M:
        try:
            return model.model_validate_json(self.body())
        except ValidationError as exc:
            detail = "; ".join(
                f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()
            )
            raise Refusal(400, "bad_body", detail) from None


@dataclass(frozen=True)
class Reply:
    status: int
    env: AnyEnvelope
    after: Callable[[], None] | None = None


Handler = Callable[["Service", Request], Reply]


@dataclass(frozen=True)
class Route:
    handler: Handler
    accepts: tuple[str, ...] = ()
    max_body: int = MAX_BODY
    command: str | None = None


def _today(command: str, data: Say) -> Envelope[Say]:
    return Envelope[Say](contract=CONTRACT_VERSION, command=command, as_of=date.today(), data=data)


def _job_envelope(job: Job) -> Envelope[Job]:
    return Envelope[Job](contract=CONTRACT_VERSION, command="job", as_of=date.today(), data=job)


def _outcome_envelope(job: Job | FinishedJob) -> Envelope[Job] | Envelope[FinishedJob]:
    if isinstance(job, FinishedJob):
        return Envelope[FinishedJob](
            contract=CONTRACT_VERSION, command="job", as_of=date.today(), data=job
        )
    return _job_envelope(job)


def hello(svc: Service, req: Request) -> Reply:
    return Reply(
        200,
        Envelope[HelloPayload](
            contract=CONTRACT_VERSION,
            command="hello",
            as_of=date.today(),
            data=HelloPayload(
                contract=CONTRACT_VERSION, engine=__version__, service_id=svc.service_id
            ),
        ),
    )


def _require_campaign(svc: Service, campaign: str, as_of: date | None) -> None:
    with svc.reader() as cur:
        accounts = engine.campaign_accounts(cur, campaign)
        on_day = bool(accounts) and engine.campaign_on(cur, campaign, as_of)
    if not accounts:
        raise Refusal(404, "no_such_campaign", f"no campaign {campaign!r} has been logged")
    if len(accounts) > 1:
        raise Refusal(404, "no_such_campaign", f"several campaigns share the id {campaign!r}")
    if not on_day:
        raise Refusal(404, "no_such_campaign", engine.say.no_campaign_data(campaign, as_of))


def _empty(command: str, as_of: date | None) -> Envelope[Empty]:
    return Envelope[Empty](
        contract=CONTRACT_VERSION,
        command=command,
        as_of=as_of or date.today(),
        data=Empty(state="empty", reason=engine.empty_reason()),
    )


def _answer[E: Envelope](
    svc: Service, command: str, plan: engine.Plan[E], campaign: str | None = None
) -> Reply:
    with svc.reader() as cur:
        try:
            engine.latest_upload_day(cur)
        except engine.EmptyLedger:
            return Reply(200, _empty(command, plan.question.as_of))
        hit = engine.peek(cur, plan)
    if hit is not None and hit.fresh:
        return Reply(200, hit.env)
    if campaign is not None:
        _require_campaign(svc, campaign, plan.question.as_of)
    failure = svc.jobs.failure(plan.question.identity)
    if failure is not None:
        return Reply(
            500,
            Envelope[Failed](
                contract=CONTRACT_VERSION,
                command=command,
                as_of=hit.env.as_of if hit else plan.question.as_of or date.today(),
                data=Failed(state="failed", job=failure, say=failure.say),
            ),
        )
    record = svc.jobs.submit(
        "recompute",
        lambda con: Done(engine.answer(con, plan)),
        reason="recompute",
        key=plan.question.identity,
    )
    job = record.wire()
    if hit is None:
        as_of = plan.question.as_of or date.today()
        return Reply(
            202,
            Envelope[Computing](
                contract=CONTRACT_VERSION,
                command=command,
                as_of=as_of,
                data=Computing(state="computing", job=job),
            ),
        )
    return Reply(
        202,
        Envelope[StaleAnswer](
            contract=CONTRACT_VERSION,
            command=command,
            as_of=hit.env.as_of,
            data=StaleAnswer(state="stale", job=job, answer=hit.env),  # type: ignore[arg-type]
        ),
    )


def run(svc: Service, req: Request) -> Reply:
    return _answer(svc, "run", engine.plan_run(as_of=req.day("as_of"), show=req.number("show", 10)))


def track_record(svc: Service, req: Request) -> Reply:
    return _answer(svc, "track-record", engine.plan_track_record(as_of=req.day("as_of")))


def readiness(svc: Service, req: Request) -> Reply:
    return _answer(svc, "readiness", engine.plan_capabilities(as_of=req.day("as_of")))


def recommendations(svc: Service, req: Request) -> Reply:
    return _answer(
        svc,
        "recommendations",
        engine.plan_brief(as_of=req.day("as_of"), limit=req.number("limit", 5)),
    )


def changes(svc: Service, req: Request) -> Reply:
    return _answer(
        svc, "changes", engine.plan_changes(as_of=req.day("as_of"), since=req.day("since"))
    )


def home(svc: Service, req: Request) -> Reply:
    limit, offset = req.number("limit", 50), req.number("offset", 0)
    if limit < 1 or offset < 0:
        raise Refusal(400, "bad_number", "limit must be 1 or more and offset 0 or more")
    return _answer(
        svc, "home", engine.plan_home(as_of=req.day("as_of"), limit=limit, offset=offset)
    )


def campaign(svc: Service, req: Request) -> Reply:
    assert req.arg is not None
    return _answer(svc, "campaign", engine.plan_campaign(req.arg, as_of=req.day("as_of")), req.arg)


def segments(svc: Service, req: Request) -> Reply:
    assert req.arg is not None
    return _answer(svc, "segments", engine.plan_segments(req.arg, as_of=req.day("as_of")), req.arg)


def why(svc: Service, req: Request) -> Reply:
    assert req.arg is not None
    with svc.reader() as cur:
        try:
            return Reply(200, engine.explain_view(cur, req.arg))
        except ValueError as exc:
            raise Refusal(404, "no_such_estimate", str(exc)) from None


def jobs(svc: Service, req: Request) -> Reply:
    return Reply(
        200,
        Envelope[JobsPayload](
            contract=CONTRACT_VERSION,
            command="jobs",
            as_of=date.today(),
            data=JobsPayload(jobs=svc.jobs.listing()),
        ),
    )


def uploads(svc: Service, req: Request) -> Reply:
    as_of = req.day("as_of")
    with svc.reader() as cur:
        try:
            return Reply(200, engine.uploads_view(cur, as_of=as_of))
        except engine.EmptyLedger:
            return Reply(200, _empty("uploads", as_of))


def job(svc: Service, req: Request) -> Reply:
    assert req.arg is not None
    record = svc.jobs.get(req.arg)
    if record is None:
        raise Refusal(404, "no_such_job", f"no job {req.arg!r}")
    with svc.reader() as cur:
        return Reply(200, _outcome_envelope(record.outcome(cur)))


def events(svc: Service, req: Request) -> Reply:
    return Reply(
        200,
        Envelope[EventsPayload](
            contract=CONTRACT_VERSION,
            command="events",
            as_of=date.today(),
            data=svc.events.since(req.number("after", 0), req.seconds("wait")),
        ),
    )


class DecisionRequest(Body):
    id: str
    verdict: Literal["pending", "approved", "rejected"]
    note: str | None = None
    as_of: date | None = None


def decision(svc: Service, req: Request) -> Reply:
    body = req.json(DecisionRequest)

    def work(con: duckdb.DuckDBPyConnection) -> Done:
        rec = engine.decide(con, body.id, body.verdict, as_of=body.as_of, note=body.note)
        day = body.as_of or engine.latest_estimates_day(con) or date.today()
        return Done(
            engine.decision_view(rec, day),
            say.decision(body.verdict),
            reread=lambda cur: engine.decision_view(rec, day),
        )

    record = svc.jobs.submit("decide", work, reason="decision")
    record.finished.wait(DECISION_WAIT)
    if record.state == "failed":
        text = record.wire().say.text
        if isinstance(record.error, ValueError):
            raise Refusal(404, "no_such_recommendation", text)
        raise Refusal(500, "decision_failed", text)
    if record.state == "done":
        return Reply(200, record.value)
    return Reply(202, _job_envelope(record.wire()))


class PreviewRequest(Body):
    path: str
    platform: str = AUTO
    known_at: date | None = None
    currency: str | None = None
    dimensions: dict[str, str] = {}


def _dimensions(items: list[str]) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise Refusal(400, "bad_dimension", f"dimension must be name=Header, got {item!r}")
        parsed[key.strip()] = value.strip()
    return parsed


def _prepared(svc: Service, file: Path, request: PreviewRequest) -> Reply:
    prepared = engine.prepare_upload(
        file,
        platform=request.platform,
        known_at=request.known_at or date.today(),
        currency=request.currency,
        mapping=None,
        dimensions=request.dimensions,
        today=date.today(),
    )
    with svc.reader() as cur:
        prepared = engine.note_overlap(cur, prepared)
        loaded = engine.is_loaded(cur, prepared.upload_id)
    svc.keep(prepared)
    return Reply(
        200,
        engine.upload_preview_view(prepared, already_loaded=loaded),
    )


def preview(svc: Service, req: Request) -> Reply:
    if req.content_type == "application/json":
        request = req.json(PreviewRequest)
        file = Path(request.path)
        if not file.is_file():
            raise errors.Refusal(
                Code.unreadable_file, f"{request.path} is not a file.", field="path"
            )
        return _prepared(svc, file, request)
    request = PreviewRequest(
        path="",
        platform=req.one("platform") or AUTO,
        known_at=req.day("known_at"),
        currency=req.one("currency"),
        dimensions=_dimensions(req.query.get("dimension", [])),
    )
    name = Path(req.one("name") or "upload.csv").name
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / name
        try:
            handle = file.open("xb")
        except (OSError, ValueError):
            raise Refusal(
                400, "bad_name", f"{name!r} is not a file name this system accepts"
            ) from None
        with handle:
            handle.write(req.body())
        return _prepared(svc, file, request)


class CommitRequest(Body):
    upload_id: str
    accepted: list[engine.IssueCode] = Field(default_factory=list)


def _committed(
    cur: duckdb.DuckDBPyConnection, report: engine.UploadReport
) -> Envelope[UploadCommitted]:
    known_at, rows = engine.uploaded(cur, report.upload_id)
    return engine.upload_written_view(report.upload_id, known_at, rows if report.rows else 0)


def commit(svc: Service, req: Request) -> Reply:
    body = req.json(CommitRequest)
    prepared = svc.prepared(body.upload_id)
    if prepared is None:
        raise errors.Refusal(Code.unknown_upload, "That upload is not waiting to be written.")
    engine.refuse_unaccepted(prepared, body.accepted)

    def work(con: duckdb.DuckDBPyConnection) -> Done:
        report = engine.commit_upload(con, prepared, body.accepted)
        return Done(
            engine.upload_committed_view(report),
            engine.say.upload_committed(report.rows),
            changed=report.rows > 0,
            reread=lambda cur: _committed(cur, report),
        )

    record = svc.jobs.submit(
        "commit_upload", work, reason="upload", key=f"commit:{prepared.upload_id}"
    )
    return Reply(202, _job_envelope(record.wire()))


def shutdown(svc: Service, req: Request) -> Reply:
    return Reply(202, _today("shutdown", say.STOPPING), after=svc.stop_soon)


ROUTES: dict[tuple[str, str], Route] = {
    ("GET", "hello"): Route(hello),
    ("GET", "run"): Route(run),
    ("GET", "track-record"): Route(track_record),
    ("GET", "readiness"): Route(readiness),
    ("GET", "recommendations"): Route(recommendations),
    ("GET", "changes"): Route(changes),
    ("GET", "home"): Route(home),
    ("GET", "campaigns/*"): Route(campaign, command="campaign"),
    ("GET", "segments/*"): Route(segments),
    ("GET", "why/*"): Route(why),
    ("GET", "jobs"): Route(jobs),
    ("GET", "jobs/*"): Route(job),
    ("GET", "uploads"): Route(uploads),
    ("GET", "events"): Route(events),
    ("POST", "decision"): Route(decision, ("application/json",)),
    ("POST", "uploads/preview"): Route(
        preview, ("application/json", "application/octet-stream"), MAX_UPLOAD
    ),
    ("POST", "uploads/commit"): Route(commit, ("application/json",)),
    ("POST", "shutdown"): Route(shutdown, ("application/json",)),
}


def resolve(method: str, path: str) -> tuple[Route, str | None] | None:
    exact = ROUTES.get((method, path))
    if exact is not None:
        return exact, None
    head, _, tail = path.partition("/")
    pattern = ROUTES.get((method, f"{head}/*"))
    if tail and pattern is not None:
        return pattern, tail
    return None


def exists(path: str) -> bool:
    head, _, tail = path.partition("/")
    return any(p == path or (tail and p == f"{head}/*") for _, p in ROUTES)


def split(raw: str) -> tuple[str, dict[str, list[str]]]:
    path, _, query = raw.partition("?")
    return path.strip("/"), parse_qs(query, keep_blank_values=True)
