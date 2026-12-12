from __future__ import annotations

import http.client
import json
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Literal, Protocol, TypeVar
from urllib.parse import quote, urlencode

import typer
from pydantic import Discriminator, Tag, TypeAdapter, ValidationError

from adperf.config import get_settings
from adperf.contract.types import (
    BriefPayload,
    CapabilitiesPayload,
    ChangesPayload,
    Code,
    DecisionAnswer,
    Empty,
    Envelope,
    ExplainPayload,
    Failed,
    FinishedJob,
    Job,
    RefusalPayload,
    RunPayload,
    Say,
    TrackRecordPayload,
    UploadCommitted,
    UploadPreview,
)
from adperf.errors import EmptyLedger, Refusal, Unanswered
from adperf.inputs.models import PreviewQuery
from adperf.inputs.types import (
    AsOf,
    Day,
    Limit,
    Note,
    RecommendationId,
    RouteId,
    Show,
    check_window,
)
from adperf.service import client, say, state

if TYPE_CHECKING:
    import duckdb

    from adperf.engine import PreparedUpload

E = TypeVar("E", bound=Envelope)  # type: ignore[type-arg]

Verdict = Literal["pending", "approved", "rejected"]
EVENT_WAIT = 20.0
REQUEST_TIMEOUT = 60.0
REFUSED = TypeAdapter(Envelope[RefusalPayload] | Envelope[Failed] | Envelope[Say])


def _is_empty(raw: bytes) -> bool:
    body = json.loads(raw)
    data = body.get("data") if isinstance(body, dict) else None
    return isinstance(data, dict) and data.get("state") == "empty"


def _has_result(value: Any) -> str:
    has = "result" in value if isinstance(value, dict) else hasattr(value, "result")
    return "finished" if has else "plain"


Outcome = Annotated[
    Annotated[FinishedJob, Tag("finished")] | Annotated[Job, Tag("plain")],
    Discriminator(_has_result),
]
OUTCOME = TypeAdapter(Envelope[Outcome])


class Upload(Protocol):
    preview: Envelope[UploadPreview]

    def commit(self, accepted: Sequence[str] = ()) -> Envelope[UploadCommitted]: ...


class Backend(Protocol):
    def run(self, as_of: AsOf | None, show: Show) -> Envelope[RunPayload]: ...

    def brief(self, as_of: AsOf | None, limit: Limit) -> Envelope[BriefPayload]: ...

    def changes(self, as_of: AsOf | None, since: Day | None) -> Envelope[ChangesPayload]: ...

    def track_record(self, as_of: AsOf | None) -> Envelope[TrackRecordPayload]: ...

    def capabilities(self, as_of: AsOf | None) -> Envelope[CapabilitiesPayload]: ...

    def explain(self, estimate_id: RouteId) -> Envelope[ExplainPayload]: ...

    def decide(
        self, recommendation_id: RecommendationId, verdict: Verdict, note: Note | None
    ) -> Envelope[DecisionAnswer]: ...

    def upload(
        self,
        file: Path,
        options: PreviewQuery,
        mapping: Path | None,
    ) -> Upload: ...


@dataclass
class LocalUpload:
    local: Local
    prepared: PreparedUpload
    preview: Envelope[UploadPreview]

    def commit(self, accepted: Sequence[str] = ()) -> Envelope[UploadCommitted]:
        from adperf import engine

        with self.local.ledger(write=True) as con:
            report = engine.commit_upload(
                con,
                self.prepared,
                [engine.IssueCode(code) for code in accepted],
                today=date.today(),
            )
        return engine.upload_committed_view(report)


class Local:
    def __init__(self, announce: Callable[[str], None]) -> None:
        self._announce = announce

    @contextmanager
    def ledger(self, write: bool = False) -> Iterator[duckdb.DuckDBPyConnection]:
        import duckdb

        from adperf.ledger import Mode, open_ledger
        from adperf.ledger_faults import refusal_for

        mode = Mode.write if write else Mode.read
        opened = open_ledger(get_settings(), mode, announce=self._announce)
        try:
            yield opened.con
        except (OSError, duckdb.Error) as exc:
            fault = refusal_for(exc, opened.path)
            if fault is None:
                raise
            raise fault from exc
        finally:
            opened.close()

    def run(self, as_of: AsOf | None, show: Show) -> Envelope[RunPayload]:
        from adperf import engine

        with self.ledger() as con:
            return engine.answer_run(con, as_of=as_of, show=show)

    def brief(self, as_of: AsOf | None, limit: Limit) -> Envelope[BriefPayload]:
        from adperf import engine

        with self.ledger() as con:
            return engine.answer_brief(con, as_of=as_of, limit=limit)

    def changes(self, as_of: AsOf | None, since: Day | None) -> Envelope[ChangesPayload]:
        from adperf import engine

        with self.ledger() as con:
            with suppress(EmptyLedger):
                check_window(as_of, since, lambda: engine.latest_upload_day(con))
            return engine.answer_changes(con, as_of=as_of, since=since)

    def track_record(self, as_of: AsOf | None) -> Envelope[TrackRecordPayload]:
        from adperf import engine

        with self.ledger() as con:
            return engine.answer_track_record(con, as_of=as_of)

    def capabilities(self, as_of: AsOf | None) -> Envelope[CapabilitiesPayload]:
        from adperf import engine

        with self.ledger() as con:
            return engine.answer_capabilities(con, as_of=as_of)

    def explain(self, estimate_id: RouteId) -> Envelope[ExplainPayload]:
        from adperf import engine

        with self.ledger() as con:
            try:
                return engine.explain_view(con, estimate_id)
            except ValueError as exc:
                raise Unanswered(say.refusal("no_such_estimate", str(exc))) from None

    def decide(
        self, recommendation_id: RecommendationId, verdict: Verdict, note: Note | None
    ) -> Envelope[DecisionAnswer]:
        from adperf import engine

        with self.ledger(write=True) as con:
            try:
                decision = engine.decide(con, recommendation_id, verdict, note=note)
            except (EmptyLedger, Refusal):
                raise
            except ValueError as exc:
                raise Refusal(Code.unknown_recommendation, str(exc), field="id") from None
            day = engine.latest_estimates_day(con) or date.today()
        return engine.decision_view(decision, day)

    def upload(
        self,
        file: Path,
        options: PreviewQuery,
        mapping: Path | None,
    ) -> Upload:
        from adperf import engine
        from adperf.mapping import load_mapping

        prepared = engine.prepare_upload(
            file,
            platform=options.platform,
            known_at=options.known_at or date.today(),
            currency=options.currency,
            mapping=load_mapping(options.platform, mapping) if mapping else None,
            dimensions=options.dimensions,
            today=date.today(),
        )
        settings = get_settings()
        loaded = False
        if settings.ledger.exists() or settings.warehouse.exists():
            with self.ledger() as con:
                prepared = engine.note_overlap(con, prepared)
                loaded = engine.is_loaded(con, prepared.upload_id)
        preview = engine.upload_preview_view(prepared, already_loaded=loaded)
        return LocalUpload(self, prepared, preview)


def _refusal(raw: bytes) -> ValueError:
    try:
        env = REFUSED.validate_json(raw, extra="ignore")
    except ValidationError:
        return ValueError("the service sent an answer adperf could not read")
    if isinstance(env.data, RefusalPayload):
        return Refusal.from_payload(env.data)
    if isinstance(env.data, Say):
        return Unanswered(env.data)
    return ValueError(env.data.say.text)


@dataclass
class RemoteUpload:
    remote: Remote
    preview: Envelope[UploadPreview]

    def commit(self, accepted: Sequence[str] = ()) -> Envelope[UploadCommitted]:
        raw = self.remote.send(
            "POST",
            "uploads/commit",
            {"upload_id": self.preview.data.upload_id, "accepted": list(accepted)},
            accept=(202,),
        )
        job = self.remote.finish(Envelope[Job].model_validate_json(raw, extra="ignore").data.id)
        return self.remote.result(job, Envelope[UploadCommitted])


class Remote:
    def __init__(self, info: state.ServiceInfo) -> None:
        self._info = info

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
        timeout: float = REQUEST_TIMEOUT,
    ) -> tuple[int, bytes]:
        headers = {"Authorization": f"Bearer {self._info.token}"}
        payload = None
        if body is not None:
            payload = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", self._info.port, timeout=timeout)
        try:
            conn.request(method, path, body=payload, headers=headers)
            response = conn.getresponse()
            return response.status, response.read()
        except (OSError, http.client.HTTPException) as exc:
            raise Refusal(
                Code.service_not_running, text=f"the adperf service did not answer: {exc}"
            ) from exc
        finally:
            conn.close()

    def send(
        self,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
        accept: tuple[int, ...] = (200,),
    ) -> bytes:
        status, raw = self.request(method, path, body)
        if status not in accept:
            raise _refusal(raw)
        return raw

    def finish(self, job_id: str) -> Job | FinishedJob:
        cursor = self._events(0, 0.0)
        while True:
            raw = self.send("GET", f"jobs/{quote(job_id)}")
            try:
                job = OUTCOME.validate_json(raw, extra="ignore").data
            except ValidationError:
                raise ValueError("the service sent a job result adperf could not read") from None
            if job.state in ("done", "failed"):
                return job
            cursor = self._events(cursor, EVENT_WAIT)

    def result(self, job: Job | FinishedJob, model: type[E]) -> E:
        if not isinstance(job, FinishedJob):
            raise Unanswered(job.say)
        if not isinstance(job.result, model):
            raise ValueError("the service finished the job with an answer adperf did not expect")
        return job.result

    def _events(self, after: int, wait: float) -> int:
        status, raw = self.request(
            "GET", f"events?after={after}&wait={wait}", timeout=wait + REQUEST_TIMEOUT
        )
        if status != 200:
            raise _refusal(raw)
        return int(json.loads(raw)["data"]["cursor"])

    def _answer(self, path: str, query: dict[str, object], model: type[E]) -> E:
        wanted = {
            k: v.isoformat() if isinstance(v, date) else v
            for k, v in query.items()
            if v is not None
        }
        target = f"{path}?{urlencode(wanted)}" if wanted else path
        while True:
            status, raw = self.request("GET", target)
            if status == 200:
                if _is_empty(raw):
                    empty = Envelope[Empty].model_validate_json(raw, extra="ignore").data
                    raise EmptyLedger(empty.reason.say.text, empty)
                return model.model_validate_json(raw, extra="ignore")
            if status != 202:
                raise _refusal(raw)
            job = self.finish(json.loads(raw)["data"]["job"]["id"])
            if job.state == "failed":
                raise Unanswered(job.say)
            if isinstance(job, FinishedJob) and isinstance(job.result, model):
                return job.result

    def run(self, as_of: AsOf | None, show: Show) -> Envelope[RunPayload]:
        return self._answer("run", {"as_of": as_of, "show": show}, Envelope[RunPayload])

    def brief(self, as_of: AsOf | None, limit: Limit) -> Envelope[BriefPayload]:
        return self._answer(
            "recommendations", {"as_of": as_of, "limit": limit}, Envelope[BriefPayload]
        )

    def changes(self, as_of: AsOf | None, since: Day | None) -> Envelope[ChangesPayload]:
        return self._answer("changes", {"as_of": as_of, "since": since}, Envelope[ChangesPayload])

    def track_record(self, as_of: AsOf | None) -> Envelope[TrackRecordPayload]:
        return self._answer("track-record", {"as_of": as_of}, Envelope[TrackRecordPayload])

    def capabilities(self, as_of: AsOf | None) -> Envelope[CapabilitiesPayload]:
        return self._answer("readiness", {"as_of": as_of}, Envelope[CapabilitiesPayload])

    def explain(self, estimate_id: RouteId) -> Envelope[ExplainPayload]:
        raw = self.send("GET", f"why/{quote(estimate_id, safe='')}")
        return Envelope[ExplainPayload].model_validate_json(raw, extra="ignore")

    def decide(
        self, recommendation_id: RecommendationId, verdict: Verdict, note: Note | None
    ) -> Envelope[DecisionAnswer]:
        body: dict[str, object] = {"id": recommendation_id, "verdict": verdict}
        if note is not None:
            body["note"] = note
        status, raw = self.request("POST", "decision", body)
        if status == 200:
            return Envelope[DecisionAnswer].model_validate_json(raw, extra="ignore")
        if status != 202:
            raise _refusal(raw)
        job = self.finish(Envelope[Job].model_validate_json(raw, extra="ignore").data.id)
        return self.result(job, Envelope[DecisionAnswer])

    def upload(
        self,
        file: Path,
        options: PreviewQuery,
        mapping: Path | None,
    ) -> Upload:
        body: dict[str, object] = {
            "path": str(file.resolve()),
            "platform": options.platform,
            "dimensions": options.dimensions,
        }
        if options.known_at is not None:
            body["known_at"] = options.known_at.isoformat()
        if options.currency is not None:
            body["currency"] = options.currency
        raw = self.send("POST", "uploads/preview", body)
        return RemoteUpload(self, Envelope[UploadPreview].model_validate_json(raw, extra="ignore"))


def choose(*, served: bool = True) -> Backend:
    if served:
        info = state.read_info(get_settings())
        if info is not None and client.probe(info).verdict == "up":
            return Remote(info)
    return Local(lambda line: typer.echo(line, err=True))
