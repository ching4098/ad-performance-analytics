from __future__ import annotations

import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs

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
from adperf.inputs.limits import MAX_BODY, MAX_UPLOAD
from adperf.inputs.params import (
    AsOfParams,
    Body,
    CampaignParams,
    ChangesParams,
    CommitRequest,
    DecisionRequest,
    EventsParams,
    HomeParams,
    NoParams,
    Params,
    PreviewQuery,
    PreviewRequest,
    RecommendationsParams,
    RouteIdParams,
    RunParams,
)
from adperf.inputs.types import check_window, parse_body, parse_query

from . import say
from .jobs import Done

JSON = "application/json"
STREAM = "application/octet-stream"

if TYPE_CHECKING:
    import duckdb

    from .app import Service

DECISION_WAIT = 2.0


class Refusal(Exception):
    def __init__(self, status: int, code: str, text: str) -> None:
        super().__init__(text)
        self.status = status
        self.say = say.refusal(code, text)


@dataclass(frozen=True)
class Request:
    content_type: str
    body: Callable[[], bytes]


@dataclass(frozen=True)
class Reply:
    status: int
    env: AnyEnvelope
    after: Callable[[], None] | None = None


Handler = Callable[["Service", Any, Request], Reply]


@dataclass(frozen=True)
class Route:
    handler: Handler
    params: type[Params]
    accepts: tuple[str, ...] = ()
    max_body: int = MAX_BODY
    command: str | None = None
    stream: type[Params] | None = None

    def build(
        self,
        query: dict[str, list[str]],
        arg: str | None,
        request: Request,
        today: date,
    ) -> Params:
        if issubclass(self.params, Body) and request.content_type == JSON:
            return parse_body(self.params, request.body(), today=today)
        model = self.stream if self.stream and request.content_type != JSON else self.params
        named = {field.alias or key for key, field in model.model_fields.items()}
        values: dict[str, Any] = {}
        for name, found in query.items():
            if name in model.repeated:
                values[name] = found
            elif len(found) > 1 and name in named:
                raise errors.Refusal(
                    Code.bad_body, f"{name} was given {len(found)} times; give it once.", field=name
                )
            else:
                values[name] = found[-1]
        if arg is not None:
            values["id"] = arg
        return parse_query(model, values, today=today)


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


def hello(svc: Service, params: NoParams, req: Request) -> Reply:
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


def _empty(command: str, as_of: date | None, empty: engine.EmptyLedger) -> Envelope[Empty]:
    return Envelope[Empty](
        contract=CONTRACT_VERSION,
        command=command,
        as_of=as_of or date.today(),
        data=Empty(state="empty", reason=engine.empty_reason(empty)),
    )


def _held_on(as_of: date | None, empty: engine.EmptyLedger) -> bool:
    return isinstance(empty, engine.AllRetracted) and as_of is not None and as_of < empty.since


def _answer[E: Envelope](
    svc: Service, command: str, plan: engine.Plan[E], campaign: str | None = None
) -> Reply:
    with svc.reader() as cur:
        try:
            engine.latest_upload_day(cur)
        except engine.EmptyLedger as empty:
            if not _held_on(plan.question.as_of, empty):
                return Reply(200, _empty(command, plan.question.as_of, empty))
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


def run(svc: Service, params: RunParams, req: Request) -> Reply:
    return _answer(svc, "run", engine.plan_run(as_of=params.as_of, show=params.show))


def track_record(svc: Service, params: AsOfParams, req: Request) -> Reply:
    return _answer(svc, "track-record", engine.plan_track_record(as_of=params.as_of))


def readiness(svc: Service, params: AsOfParams, req: Request) -> Reply:
    return _answer(svc, "readiness", engine.plan_capabilities(as_of=params.as_of))


def recommendations(svc: Service, params: RecommendationsParams, req: Request) -> Reply:
    return _answer(
        svc, "recommendations", engine.plan_brief(as_of=params.as_of, limit=params.limit)
    )


def _check_window(svc: Service, params: ChangesParams) -> None:
    with svc.reader() as cur:
        try:
            check_window(params.as_of, params.since, lambda: engine.latest_upload_day(cur))
        except engine.EmptyLedger:
            return


def changes(svc: Service, params: ChangesParams, req: Request) -> Reply:
    _check_window(svc, params)
    return _answer(svc, "changes", engine.plan_changes(as_of=params.as_of, since=params.since))


def home(svc: Service, params: HomeParams, req: Request) -> Reply:
    return _answer(
        svc,
        "home",
        engine.plan_home(as_of=params.as_of, limit=params.limit, offset=params.offset),
    )


def campaign(svc: Service, params: CampaignParams, req: Request) -> Reply:
    return _answer(svc, "campaign", engine.plan_campaign(params.id, as_of=params.as_of), params.id)


def segments(svc: Service, params: CampaignParams, req: Request) -> Reply:
    return _answer(svc, "segments", engine.plan_segments(params.id, as_of=params.as_of), params.id)


def why(svc: Service, params: RouteIdParams, req: Request) -> Reply:
    with svc.reader() as cur:
        try:
            return Reply(200, engine.explain_view(cur, params.id))
        except ValueError as exc:
            raise Refusal(404, "no_such_estimate", str(exc)) from None


def jobs(svc: Service, params: NoParams, req: Request) -> Reply:
    return Reply(
        200,
        Envelope[JobsPayload](
            contract=CONTRACT_VERSION,
            command="jobs",
            as_of=date.today(),
            data=JobsPayload(jobs=svc.jobs.listing()),
        ),
    )


def uploads(svc: Service, params: AsOfParams, req: Request) -> Reply:
    with svc.reader() as cur:
        try:
            return Reply(200, engine.uploads_view(cur, as_of=params.as_of))
        except engine.EmptyLedger as empty:
            return Reply(200, _empty("uploads", params.as_of, empty))


def job(svc: Service, params: RouteIdParams, req: Request) -> Reply:
    record = svc.jobs.get(params.id)
    if record is None:
        raise Refusal(404, "no_such_job", f"no job {params.id!r}")
    with svc.reader() as cur:
        return Reply(200, _outcome_envelope(record.outcome(cur)))


def events(svc: Service, params: EventsParams, req: Request) -> Reply:
    return Reply(
        200,
        Envelope[EventsPayload](
            contract=CONTRACT_VERSION,
            command="events",
            as_of=date.today(),
            data=svc.events.since(params.after, params.wait),
        ),
    )


def decision(svc: Service, body: DecisionRequest, req: Request) -> Reply:
    def work(con: duckdb.DuckDBPyConnection) -> Done:
        decision = engine.decide(con, body.id, body.verdict, as_of=body.as_of, note=body.note)
        day = body.as_of or engine.latest_estimates_day(con) or date.today()
        return Done(
            engine.decision_view(decision, day),
            say.decision(body.verdict, decision.outcome),
            changed=decision.outcome == "recorded",
            reread=lambda cur: engine.decision_view(decision, day),
        )

    record = svc.jobs.submit("decide", work, reason="decision")
    record.finished.wait(DECISION_WAIT)
    if record.state == "failed":
        text = record.wire().say.text
        if isinstance(record.error, errors.Refusal):
            raise record.error
        if isinstance(record.error, ValueError):
            raise errors.Refusal(Code.unknown_recommendation, text, field="id")
        raise Refusal(500, "decision_failed", text)
    if record.state == "done":
        return Reply(200, record.value)
    return Reply(202, _job_envelope(record.wire()))


def _prepared(svc: Service, file: Path, request: PreviewRequest | PreviewQuery) -> Reply:
    prepared = engine.prepare_upload(
        file,
        platform=request.platform,
        known_at=request.known_at or svc.today(),
        currency=request.currency,
        mapping=None,
        dimensions=request.dimensions,
        today=svc.today(),
    )
    with svc.reader() as cur:
        prepared = engine.note_overlap(cur, prepared)
        loaded = engine.is_loaded(cur, prepared.upload_id)
    svc.keep(prepared)
    return Reply(
        200,
        engine.upload_preview_view(prepared, already_loaded=loaded),
    )


def preview(svc: Service, params: PreviewRequest | PreviewQuery, req: Request) -> Reply:
    if isinstance(params, PreviewRequest):
        file = Path(params.path)
        if not file.is_file():
            raise errors.Refusal(
                Code.unreadable_file, f"{params.path} is not a file.", field="path"
            )
        return _prepared(svc, file, params)
    name = Path(params.name).name
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / name
        try:
            handle = file.open("xb")
        except (OSError, ValueError):
            raise errors.Refusal(
                Code.bad_text,
                f"name {name!r} is not a file name this system accepts.",
                field="name",
            ) from None
        with handle:
            handle.write(req.body())
        return _prepared(svc, file, params)


def _committed(
    cur: duckdb.DuckDBPyConnection, report: engine.UploadReport
) -> Envelope[UploadCommitted]:
    known_at, rows = engine.uploaded(cur, report.upload_id)
    return engine.upload_written_view(
        report.upload_id, known_at, rows if report.rows else 0, restored=report.restored
    )


def commit(svc: Service, body: CommitRequest, req: Request) -> Reply:
    prepared = svc.prepared(body.upload_id)
    if prepared is None:
        raise errors.Refusal(Code.unknown_upload, "That upload is not waiting to be written.")
    engine.refuse_unaccepted(prepared, body.accepted)

    def work(con: duckdb.DuckDBPyConnection) -> Done:
        report = engine.commit_upload(con, prepared, body.accepted, today=svc.today())
        return Done(
            engine.upload_committed_view(report),
            engine.say.upload_committed(report.rows, report.restored),
            changed=report.rows > 0 or report.restored,
            reread=lambda cur: _committed(cur, report),
        )

    record = svc.jobs.submit(
        "commit_upload", work, reason="upload", key=f"commit:{prepared.upload_id}"
    )
    return Reply(202, _job_envelope(record.wire()))


def shutdown(svc: Service, params: NoParams, req: Request) -> Reply:
    return Reply(202, _today("shutdown", say.STOPPING), after=svc.stop_soon)


ROUTES: dict[tuple[str, str], Route] = {
    ("GET", "hello"): Route(hello, NoParams),
    ("GET", "run"): Route(run, RunParams),
    ("GET", "track-record"): Route(track_record, AsOfParams),
    ("GET", "readiness"): Route(readiness, AsOfParams),
    ("GET", "recommendations"): Route(recommendations, RecommendationsParams),
    ("GET", "changes"): Route(changes, ChangesParams),
    ("GET", "home"): Route(home, HomeParams),
    ("GET", "campaigns/*"): Route(campaign, CampaignParams, command="campaign"),
    ("GET", "segments/*"): Route(segments, CampaignParams),
    ("GET", "why/*"): Route(why, RouteIdParams),
    ("GET", "jobs"): Route(jobs, NoParams),
    ("GET", "jobs/*"): Route(job, RouteIdParams),
    ("GET", "uploads"): Route(uploads, AsOfParams),
    ("GET", "events"): Route(events, EventsParams),
    ("POST", "decision"): Route(decision, DecisionRequest, (JSON,)),
    ("POST", "uploads/preview"): Route(
        preview, PreviewRequest, (JSON, STREAM), MAX_UPLOAD, stream=PreviewQuery
    ),
    ("POST", "uploads/commit"): Route(commit, CommitRequest, (JSON,)),
    ("POST", "shutdown"): Route(shutdown, NoParams, (JSON,)),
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
    return path.removeprefix("/"), parse_qs(query, keep_blank_values=True)
