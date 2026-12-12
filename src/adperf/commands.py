from __future__ import annotations

import io
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn

import typer

from adperf import backend
from adperf.config import get_settings
from adperf.contract.render import text_of
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnyEnvelope,
    Code,
    Empty,
    Envelope,
    RefusalPayload,
    Say,
)
from adperf.errors import EmptyLedger, Refusal, Unanswered
from adperf.inputs.models import (
    AsOfParams,
    ChangesCommandParams,
    DecisionRequest,
    Params,
    PreviewQuery,
    RecommendationsParams,
    RouteIdParams,
    RunParams,
)
from adperf.inputs.types import parse_query
from adperf.platforms import AUTO, PLATFORMS

if TYPE_CHECKING:
    from adperf.loading import LoadResult
    from adperf.service.client import Probe
    from adperf.service.state import ServiceInfo
    from adperf.sources.base import Source

app = typer.Typer(help="Local-first ad performance analytics.", no_args_is_help=True)
sources_app = typer.Typer(help="Inspect registered data sources.", no_args_is_help=True)
ingest_app = typer.Typer(help="Ingest your own files.", no_args_is_help=True)
analyze_app = typer.Typer(help="Run starter analyses on the marts.", no_args_is_help=True)
app.add_typer(sources_app, name="sources")
app.add_typer(ingest_app, name="ingest")
app.add_typer(analyze_app, name="analyze")


@app.callback()
def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")


secret_app = typer.Typer(
    help="API tokens in the OS credential store, never in files.", no_args_is_help=True
)
app.add_typer(secret_app, name="secret")
recommend_app = typer.Typer(help="Approve or reject recommendations.", no_args_is_help=True)
app.add_typer(recommend_app, name="recommend")
_NOT_ANSWERING: dict[str, str] = {
    "stale": "service file found but pid {pid} is not answering; it is stale",
    "foreign": "service file found but port {port} is answered by something else; it is stale",
    "silent": "service pid {pid} is running but has not answered yet; its file is kept",
}
_REMOVED: dict[str, str] = {
    "stale": "removed a stale service file; no service was running",
    "foreign": "removed a stale service file; port {port} is answered by something else",
}
service_app = typer.Typer(help="The local service that owns the ledger.", no_args_is_help=True)
app.add_typer(service_app, name="service")

OptionsArg = typer.Option(None, "--option", "-o", help="Source option as key=value (repeatable).")
JsonOpt = typer.Option(False, "--json", help="Print the versioned JSON contract, not text.")
DAY = "YYYY-MM-DD"


LEDGER_HELD = (
    "the ledger is in use by the adperf service or another process; "
    "run `adperf service stop` and try again"
)
JsonAnswer = Envelope[RefusalPayload] | Envelope[Say] | Envelope[Empty]


@contextmanager
def _friendly_errors(as_json: bool = False, command: str = "") -> Iterator[None]:
    try:
        yield
    except Exception as exc:
        if not _reportable(exc):
            raise
        answer = _json_answer(command, exc) if as_json else None
        if answer is not None:
            typer.echo(answer.model_dump_json())
        else:
            shown = LEDGER_HELD if _ledger_held(exc) else str(exc)
            typer.secho(f"error: {shown}", fg=typer.colors.RED, err=True)
        raise typer.Exit(exc.exit if isinstance(exc, Refusal) else 1) from exc


def _json_answer(command: str, exc: Exception) -> JsonAnswer | None:
    today = date.today()
    if isinstance(exc, Refusal):
        return _refused(command, exc)
    if _ledger_held(exc):
        return _refused(command, Refusal(Code.ledger_locked))
    if isinstance(exc, Unanswered):
        return Envelope[Say](contract=CONTRACT_VERSION, command=command, as_of=today, data=exc.say)
    if isinstance(exc, EmptyLedger):
        return Envelope[Empty](
            contract=CONTRACT_VERSION,
            command=command,
            as_of=today,
            data=exc.empty or _empty_answer(exc),
        )
    return None


def _empty_answer(empty: EmptyLedger) -> Empty:
    from adperf import engine

    return Empty(state="empty", reason=engine.empty_reason(empty))


def _refused(command: str, refusal: Refusal) -> Envelope[RefusalPayload]:
    return Envelope[RefusalPayload](
        contract=CONTRACT_VERSION, command=command, as_of=date.today(), data=refusal.payload()
    )


def _parsed[P: Params](model: type[P], **given: str | list[str] | None) -> P:
    values = {name: value for name, value in given.items() if value is not None}
    return parse_query(model, values, today=date.today())


def _ledger_held(exc: Exception) -> bool:
    from adperf.ledger import LedgerInUse

    return isinstance(exc, LedgerInUse)


def _reportable(exc: Exception) -> bool:
    if isinstance(exc, ValueError):
        return True
    from adperf.http import HttpError
    from adperf.ledger import LedgerInUse
    from adperf.sources.base import SourceError

    return isinstance(exc, SourceError | HttpError | LedgerInUse)


def _parse_options(options: list[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in options or []:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise typer.BadParameter(f"expected key=value, got {item!r}")
        parsed[key.strip()] = value.strip()
    return parsed


def _report_loads(results: list[LoadResult]) -> None:
    for r in results:
        state = "skipped (already loaded)" if r.skipped else f"{r.rows} rows"
        typer.echo(f"  {r.table:<32} {r.file.name}: {state}")


@app.command()
def init() -> None:
    """Create the data directories and the DuckDB warehouse."""
    from adperf.warehouse import connect

    s = get_settings()
    for d in (s.raw_dir, s.cache_dir):
        d.mkdir(parents=True, exist_ok=True)
    connect(settings=s).close()
    typer.echo(f"data dir:  {s.data_dir.resolve()}")
    typer.echo(f"warehouse: {s.warehouse.resolve()}")


@sources_app.command("list")
def sources_list() -> None:
    """List every registered source with its licence and capabilities."""
    from adperf.sources.base import all_sources

    for cls in all_sources():
        caps = ", ".join(sorted(c.value for c in cls.capabilities))
        typer.echo(f"{cls.name:<22} {cls.route.value:<15} {caps}")
        typer.echo(f"{'':<22} licence: {cls.licence}")
        typer.echo(f"{'':<22} {cls.description}")


def _source(name: str, options: list[str] | None) -> Source:
    from adperf.sources.base import get_source

    return get_source(name, **_parse_options(options))


@app.command()
def fetch(name: str, option: list[str] | None = OptionsArg) -> None:
    """Download a source into data/raw/<source>/<today>/."""
    with _friendly_errors():
        src = _source(name, option)
        dest = src.settings.landing_dir(src.name)
        files = src.fetch(dest)
    typer.echo(f"landed {len(files)} file(s) in {dest}")
    for f in files:
        typer.echo(f"  {f.name}")


@app.command()
def load(
    names: list[str] = typer.Argument(..., help="One or more source names."),
    option: list[str] | None = OptionsArg,
) -> None:
    """Load every landed file of one or more sources into raw.* (loaded files are skipped)."""
    from adperf.sources.base import SourceError
    from adperf.warehouse import connect

    for name in names:
        typer.echo(f"loading {name}...")
        with _friendly_errors():
            src = _source(name, option)
            files = src.landed_files()
            if not files:
                raise SourceError(f"nothing landed for {name}; run `adperf fetch {name}` first")
            con = connect(settings=src.settings)
            try:
                results = src.load(con, files)
            finally:
                con.close()
        _report_loads(results)


@ingest_app.command("upload")
def ingest_upload(
    file: Path = typer.Argument(..., help="The export to read."),
    platform: str = typer.Option(AUTO, help=f"auto, or one of: {', '.join(PLATFORMS)}"),
    currency: str | None = typer.Option(None, help="Currency if the export doesn't say."),
    mapping: Path | None = typer.Option(None, help="Custom mapping YAML."),
    known_at: str | None = typer.Option(
        None, "--known-at", metavar=DAY, help="Day the export was taken (default today)."
    ),
    dimension: list[str] | None = typer.Option(
        None, "--dimension", help='Segment column as name=Header, e.g. age="Age" (repeatable).'
    ),
    yes: bool = typer.Option(False, "--yes", help="Write without asking."),
    accept: list[str] | None = typer.Option(
        None,
        "--accept",
        help="Write the file although it has this problem, by issue code (repeatable).",
    ),
    as_json: bool = JsonOpt,
) -> None:
    """Show how an ad platform export is read, then (after you confirm) append it to the ledger."""
    with _friendly_errors(as_json, "upload.preview"):
        options = _parsed(
            PreviewQuery,
            platform=platform,
            known_at=known_at,
            currency=currency,
            dimension=dimension,
        )
        up = backend.choose(served=mapping is None).upload(file, options, mapping)
        accepted = _accepted_codes(accept)
        preview = up.preview.data
        blocked = any(
            i.severity == "block" and not (i.overridable and i.code in accepted)
            for i in preview.quality
        )
        loaded = preview.already_loaded
        if as_json and (blocked or not yes):
            _emit(up.preview, True)
            raise typer.Exit(1 if blocked else 0)
        if not as_json:
            _emit(up.preview, False)
        if blocked:
            raise typer.Exit(1)
        if not (yes or loaded):
            if not _interactive():
                typer.secho("not written: add --yes to write", err=True)
                raise typer.Exit(2)
            if not _confirmed("Write them?"):
                typer.secho("not written", err=True)
                raise typer.Exit(2)
        committed = up.commit(accepted)
    _emit(committed, as_json)


def _accepted_codes(codes: list[str] | None) -> list[str]:
    from adperf.engine import POLICY

    overridable = [c.value for c, p in POLICY.items() if p.overridable]
    for code in codes or []:
        if code not in overridable:
            raise Refusal(
                Code.bad_choice,
                f"{code!r} is not a problem you can accept. Choose from {', '.join(overridable)}.",
                field="accept",
            )
    return list(codes or [])


def _interactive() -> bool:
    return sys.stdin.isatty()


def _confirmed(question: str) -> bool:
    try:
        return typer.confirm(question, default=False)
    except typer.Abort:
        return False


AsOf = typer.Option(None, "--as-of", metavar=DAY, help="Answer as of this day.")


def _emit(env: AnyEnvelope, as_json: bool, *, show: int = 10) -> None:
    typer.echo(env.model_dump_json() if as_json else text_of(env, show=show))


@app.command("capabilities")
def capabilities_cmd(as_of: str | None = AsOf, as_json: bool = JsonOpt) -> None:
    """What the uploaded data supports, and what to upload for the rest."""
    with _friendly_errors(as_json, "capabilities"):
        params = _parsed(AsOfParams, as_of=as_of)
        env = backend.choose().capabilities(params.as_of)
    _emit(env, as_json)


@app.command("version")
def version_cmd(as_json: bool = JsonOpt) -> None:
    """The engine version, the contract version and the analyses the engine runs."""
    from adperf import engine

    _emit(engine.version_view(date.today()), as_json)


@app.command("run")
def run_cmd(
    as_of: str | None = AsOf,
    show: str = typer.Option("10", metavar="INTEGER", help="Forecasts to print."),
    as_json: bool = JsonOpt,
) -> None:
    """Answer everything the data supports, log it, and list recommendations."""
    with _friendly_errors(as_json, "run"):
        params = _parsed(RunParams, as_of=as_of, show=show)
        env = backend.choose().run(params.as_of, params.show)
    _emit(env, as_json, show=params.show)


@app.command("explain")
def explain_cmd(estimate_id: str, as_json: bool = JsonOpt) -> None:
    """Explain one logged answer in plain language."""
    with _friendly_errors(as_json, "explain"):
        params = _parsed(RouteIdParams, id=estimate_id)
        env = backend.choose().explain(params.id)
    _emit(env, as_json)


@app.command("track-record")
def track_record_cmd(as_of: str | None = AsOf, as_json: bool = JsonOpt) -> None:
    """How earlier forecasts did once their outcome was known."""
    with _friendly_errors(as_json, "track-record"):
        params = _parsed(AsOfParams, as_of=as_of)
        env = backend.choose().track_record(params.as_of)
    _emit(env, as_json)


@app.command("brief")
def brief_cmd(
    as_of: str | None = AsOf,
    limit: str = typer.Option(
        "5", metavar="INTEGER", help="Recommendations to show; the rest are counted."
    ),
    as_json: bool = JsonOpt,
) -> None:
    """The day's recommendations, best first, and how approved ones turned out."""
    with _friendly_errors(as_json, "brief"):
        params = _parsed(RecommendationsParams, as_of=as_of, limit=limit)
        env = backend.choose().brief(params.as_of, params.limit)
    _emit(env, as_json)


@app.command("changes")
def changes_cmd(
    since: str | None = typer.Option(
        None,
        "--since",
        metavar=DAY,
        help="First day of the period to explain; it is compared with as many days before. "
        "Default: the last 7 days.",
    ),
    as_of: str | None = AsOf,
    show: str = typer.Option("10", metavar="INTEGER", help="Campaigns to print."),
    as_json: bool = JsonOpt,
) -> None:
    """What changed against the period before, whether it is real, and where it came from."""
    with _friendly_errors(as_json, "changes"):
        params = _parsed(ChangesCommandParams, as_of=as_of, since=since, show=show)
        env = backend.choose().changes(params.as_of, params.since)
    _emit(env, as_json, show=params.show)


@recommend_app.command("approve")
def recommend_approve(
    recommendation_id: str, note: str | None = typer.Option(None), as_json: bool = JsonOpt
) -> None:
    """Approve a recommendation from the latest run."""
    _decide(recommendation_id, "approved", note, as_json)


@recommend_app.command("reject")
def recommend_reject(
    recommendation_id: str, note: str | None = typer.Option(None), as_json: bool = JsonOpt
) -> None:
    """Reject a recommendation from the latest run."""
    _decide(recommendation_id, "rejected", note, as_json)


@recommend_app.command("undo")
def recommend_undo(recommendation_id: str, as_json: bool = JsonOpt) -> None:
    """Undo a decision: the recommendation is pending again."""
    _decide(recommendation_id, "pending", None, as_json)


def _decide(recommendation_id: str, verdict: str, note: str | None, as_json: bool) -> None:
    with _friendly_errors(as_json, "decision"):
        body = _parsed(DecisionRequest, id=recommendation_id, verdict=verdict, note=note)
        rec = backend.choose().decide(body.id, body.verdict, body.note)
    if as_json:
        _emit(rec, True)
        return
    suffix = (
        "  (already recorded, nothing changed)" if rec.data.outcome == "already_recorded" else ""
    )
    typer.echo(f"{rec.data.recommendation_id}  {rec.data.say.text}  [{rec.data.verdict}]{suffix}")


@app.command("serve")
def serve_cmd() -> None:
    """Run the local service: one process owns the ledger and answers over 127.0.0.1."""
    import signal

    import duckdb

    from adperf.ledger import LedgerInUse
    from adperf.service import state
    from adperf.service.app import Service

    settings = get_settings()
    try:
        service = Service(settings)
    except LedgerInUse:
        with _friendly_errors():
            running = state.read_info(settings)
        who = f"service pid {running.pid} on port {running.port}" if running else "another process"
        typer.secho(f"error: the ledger {settings.ledger} is in use by {who}", fg="red", err=True)
        raise typer.Exit(1) from None
    except (OSError, duckdb.Error) as exc:
        _startup_failed(exc)
    signal.signal(signal.SIGTERM, lambda *_: service.stop_soon())
    try:
        service.start()
    except (OSError, state.StateError, subprocess.CalledProcessError) as exc:
        _startup_failed(exc)
    typer.echo(f"serving on 127.0.0.1:{service.port}; details in {state.info_path(settings)}")
    try:
        service.wait()
    except KeyboardInterrupt:
        service.stop()


def _startup_failed(exc: Exception) -> NoReturn:
    lines = str(exc).strip().splitlines()
    typer.secho(f"error: {lines[0] if lines else type(exc).__name__}", fg="red", err=True)
    raise typer.Exit(1) from None


def _probe_patiently(info: ServiceInfo) -> Probe:
    from adperf.service import client

    found = client.probe(info, client.PROBE_WAIT)
    if found.verdict != "silent":
        return found
    typer.secho(f"waiting for the service (up to {client.PATIENT_WAIT:.0f} s)", err=True)
    return client.probe(info, client.PATIENT_WAIT)


@service_app.command("status")
def service_status(as_json: bool = JsonOpt) -> None:
    """Say whether the service is running, and which version."""
    from adperf.service import state

    with _friendly_errors(as_json, "hello"):
        info = state.read_info(get_settings())
        if info is None and as_json:
            raise Refusal(Code.service_not_running)
    if info is None:
        typer.echo("no service is running")
        raise typer.Exit(1)
    found = _probe_patiently(info)
    if found.hello is None:
        typer.echo(_NOT_ANSWERING[found.verdict].format(pid=info.pid, port=info.port))
        raise typer.Exit(1)
    _emit(found.hello, as_json)


def _remove_damaged(path: Path, damaged: Refusal) -> None:
    with _friendly_errors():
        try:
            path.unlink(missing_ok=True)
        except OSError:
            raise damaged from None
    typer.echo(
        f"removed a damaged service file at {path}. A service may still be running without it "
        "and holding the ledger: if a command says the ledger is in use, end the "
        "`adperf serve` process (Task Manager on Windows, `ps` on macOS and Linux)."
    )


@service_app.command("stop")
def service_stop() -> None:
    """Stop the service after it finishes the writes it has queued."""
    from adperf.service import client, state

    settings = get_settings()
    try:
        info = state.read_info(settings)
    except state.DamagedInfo as damaged:
        _remove_damaged(state.info_path(settings), damaged)
        return
    except Refusal as unreadable:
        with _friendly_errors():
            raise unreadable from None
    if info is None:
        typer.echo("no service is running")
        return
    found = _probe_patiently(info)
    if found.verdict == "silent":
        typer.secho(
            _NOT_ANSWERING["silent"].format(pid=info.pid, port=info.port), fg="red", err=True
        )
        raise typer.Exit(1)
    if found.verdict in ("stale", "foreign"):
        state.info_path(settings).unlink(missing_ok=True)
        typer.echo(_REMOVED[found.verdict].format(pid=info.pid, port=info.port))
        return
    with _friendly_errors():
        stopped = client.stop(settings, info)
    if not stopped:
        typer.secho("error: the service did not stop in time", fg="red", err=True)
        raise typer.Exit(1)
    typer.echo("stopped")


@app.command()
def build() -> None:
    """Create staging views and mart tables from whatever raw data is loaded."""
    from adperf.build import run_build
    from adperf.warehouse import connect

    con = connect()
    try:
        results = run_build(con)
    finally:
        con.close()
    for r in results:
        line = f"  {r.status:<8} {r.name}"
        typer.echo(f"{line}  ({r.detail})" if r.detail else line)
    if any(r.status == "error" for r in results):
        raise typer.Exit(1)


@app.command()
def query(sql: str, max_rows: int = typer.Option(50, help="Rows to print.")) -> None:
    """Run SQL against the warehouse and print the result."""
    import duckdb

    from adperf.duck import open_duckdb

    path = get_settings().warehouse
    if not path.exists():
        typer.secho(
            f"error: no warehouse at {path}; run `adperf init`", fg=typer.colors.RED, err=True
        )
        raise typer.Exit(1)
    try:
        con = open_duckdb(path, read_only=True)
    except duckdb.IOException as exc:
        typer.secho(f"error: cannot open {path} read-only: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    try:
        rel = con.sql(sql)
        if rel is None:
            typer.echo("ok")
        else:
            rel.show(max_rows=max_rows)
    except Exception as exc:
        typer.secho(f"error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    finally:
        con.close()


@analyze_app.command("ctr")
def analyze_ctr(
    dataset: str = typer.Option("avazu_x1"),
    limit: int = typer.Option(500_000, help="Reservoir sample size, 1 to 10,000,000."),
) -> None:
    """Hashed logistic-regression CTR baseline on marts.fct_ctr_events."""
    from adperf.analysis.ctr_baseline import run_on_warehouse
    from adperf.warehouse import connect

    with _friendly_errors():
        con = connect()
        try:
            r = run_on_warehouse(con, dataset, limit=limit)
        finally:
            con.close()
    typer.echo(f"{dataset}: AUC {r.auc:.4f}  logloss {r.logloss:.4f}  CTR {r.base_rate:.4f}")
    typer.echo(f"train {r.n_train:,} / test {r.n_test:,} rows")


@analyze_app.command("uplift")
def analyze_uplift(
    dataset: str = typer.Option("hillstrom"),
    outcome: str = typer.Option("visit"),
    method: str = typer.Option("two_model", help="two_model or s_learner"),
    limit: int = typer.Option(200_000, help="Reservoir sample size, 1 to 10,000,000."),
) -> None:
    """Two-model or S-learner uplift baseline, scored by the Qini coefficient."""
    from adperf.analysis.uplift_qini import evaluate_uplift, load_uplift_frame
    from adperf.warehouse import connect

    if method not in ("two_model", "s_learner"):
        raise typer.BadParameter("method must be two_model or s_learner")
    with _friendly_errors():
        con = connect()
        try:
            df, features = load_uplift_frame(con, dataset, outcome, limit=limit)
        finally:
            con.close()
        r = evaluate_uplift(
            df,
            features=features,
            outcome_col=outcome,
            method=method,  # type: ignore[arg-type]
        )
    typer.echo(f"{dataset}/{outcome} {r.method}: Qini {r.qini:.4f}  (area {r.qini_area:.2f})")
    typer.echo(f"observed ATE on test {r.ate_test:.4f}; train {r.n_train:,} / test {r.n_test:,}")


@secret_app.command("set")
def secret_set(name: str) -> None:
    """Store or replace a token. Paste it at the prompt, or pipe it on stdin."""
    import sys

    from adperf import secrets

    with _friendly_errors():
        interactive = sys.stdin.isatty()
        value = typer.prompt(name, hide_input=True) if interactive else sys.stdin.read()
        try:
            secrets.set_secret(name, value)
        except secrets.SecretError as exc:
            raise ValueError(str(exc)) from exc
    typer.echo(f"{name}: {secrets.describe(name)}")


@secret_app.command("status")
def secret_status() -> None:
    """Show which tokens are set, without printing them."""
    from adperf import secrets

    for name, what in secrets.SECRETS.items():
        typer.echo(f"{name:<12} {secrets.describe(name)}  ({what})")


@secret_app.command("delete")
def secret_delete(name: str) -> None:
    """Remove a token from the OS credential store."""
    from adperf import secrets

    with _friendly_errors():
        try:
            removed = secrets.delete_secret(name)
        except secrets.SecretError as exc:
            raise ValueError(str(exc)) from exc
    typer.echo(f"{name}: {'deleted' if removed else 'was not set'}")


if __name__ == "__main__":
    app()
