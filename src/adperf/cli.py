from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import duckdb
import typer

from adperf import engine
from adperf.build import run_build
from adperf.config import get_settings
from adperf.contract.render import text_of
from adperf.contract.types import AnyEnvelope
from adperf.http import HttpError
from adperf.loading import LoadResult
from adperf.mapping import PLATFORMS, MappingError, load_mapping
from adperf.sources.base import Source, SourceError, all_sources, get_source
from adperf.warehouse import connect

app = typer.Typer(help="Local-first ad performance analytics.", no_args_is_help=True)
sources_app = typer.Typer(help="Inspect registered data sources.", no_args_is_help=True)
ingest_app = typer.Typer(help="Ingest your own files.", no_args_is_help=True)
analyze_app = typer.Typer(help="Run starter analyses on the marts.", no_args_is_help=True)
app.add_typer(sources_app, name="sources")
app.add_typer(ingest_app, name="ingest")
app.add_typer(analyze_app, name="analyze")
secret_app = typer.Typer(
    help="API tokens in the OS credential store, never in files.", no_args_is_help=True
)
app.add_typer(secret_app, name="secret")
recommend_app = typer.Typer(help="Approve or reject recommendations.", no_args_is_help=True)
app.add_typer(recommend_app, name="recommend")

OptionsArg = typer.Option(None, "--option", "-o", help="Source option as key=value (repeatable).")


@contextmanager
def _friendly_errors() -> Iterator[None]:
    try:
        yield
    except (SourceError, HttpError, MappingError, ValueError) as exc:
        typer.secho(f"error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc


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
    s = get_settings()
    for d in (s.raw_dir, s.cache_dir):
        d.mkdir(parents=True, exist_ok=True)
    connect(settings=s).close()
    typer.echo(f"data dir:  {s.data_dir.resolve()}")
    typer.echo(f"warehouse: {s.warehouse.resolve()}")


@sources_app.command("list")
def sources_list() -> None:
    """List every registered source with its licence and capabilities."""
    for cls in all_sources():
        caps = ", ".join(sorted(c.value for c in cls.capabilities))
        typer.echo(f"{cls.name:<22} {cls.route.value:<15} {caps}")
        typer.echo(f"{'':<22} licence: {cls.licence}")
        typer.echo(f"{'':<22} {cls.description}")


def _source(name: str, options: list[str] | None) -> Source:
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
    file: Path = typer.Argument(..., exists=True, dir_okay=False),
    platform: str = typer.Option("generic", help=f"One of: {', '.join(PLATFORMS)}"),
    currency: str | None = typer.Option(None, help="Currency if the export doesn't say."),
    mapping: Path | None = typer.Option(None, help="Custom mapping YAML."),
    known_at: datetime | None = typer.Option(
        None, "--known-at", formats=["%Y-%m-%d"], help="Day the export was taken (default today)."
    ),
    dimension: list[str] | None = typer.Option(
        None, "--dimension", help='Segment column as name=Header, e.g. age="Age" (repeatable).'
    ),
) -> None:
    """Map an ad platform export, check it, and append it to the ledger."""
    with _friendly_errors(), _warehouse() as con:
        report = engine.ingest_export(
            con,
            file,
            platform=platform,
            known_at=known_at.date() if known_at else date.today(),
            currency=currency,
            mapping=load_mapping(platform, mapping) if mapping else None,
            dimensions=_parse_options(dimension),
        )
    cut = report.breakdown.key or "total"
    state = f"{report.rows} rows" if report.rows else "skipped (already loaded)"
    typer.echo(f"upload {report.upload_id[:8]}  known {report.known_at}  breakdown: {cut}  {state}")
    typer.echo("matched columns:")
    for target, header in report.matched.items():
        typer.echo(f"  {target:<17} <- {header}")
    for issue in report.quality.issues:
        typer.echo(f"  {issue.severity.value:<8} {issue.code.value}: {issue.detail}")


@contextmanager
def _warehouse() -> Iterator[duckdb.DuckDBPyConnection]:
    con = connect()
    try:
        yield con
    finally:
        con.close()


def _day(value: datetime | None) -> date | None:
    return value.date() if value else None


AsOf = typer.Option(None, "--as-of", formats=["%Y-%m-%d"], help="Answer as of this day.")


JsonOpt = typer.Option(False, "--json", help="Print the versioned JSON contract, not text.")


def _emit(env: AnyEnvelope, as_json: bool) -> None:
    typer.echo(env.model_dump_json() if as_json else text_of(env))


@app.command("capabilities")
def capabilities_cmd(as_of: datetime | None = AsOf, as_json: bool = JsonOpt) -> None:
    """What the uploaded data supports, and what to upload for the rest."""
    with _friendly_errors(), _warehouse() as con:
        env = engine.capabilities_view(con, as_of=_day(as_of))
    _emit(env, as_json)


@app.command("version")
def version_cmd(as_json: bool = JsonOpt) -> None:
    """The engine version, the contract version and the analyses the engine runs."""
    _emit(engine.version_view(date.today()), as_json)


@app.command("run")
def run_cmd(
    as_of: datetime | None = AsOf,
    show: int = typer.Option(10, help="Forecasts to print."),
) -> None:
    """Answer everything the data supports, log it, and list recommendations."""
    with _friendly_errors(), _warehouse() as con:
        report = engine.run(con, as_of=_day(as_of))
        totals = report.totals
        if totals:
            typer.echo(
                f"as of {report.as_of}, recent days per campaign once late conversions arrive:"
            )
            campaigns = list(dict.fromkeys(e.finding.subject.entity for e in totals))
            for est in totals:
                if est.finding.subject.entity in campaigns[:show]:
                    headline = engine.say.headline(est).text
                    typer.echo(f"  {est.estimate_id[:8]}  {headline}")
            if len(campaigns) > show:
                typer.echo(f"  ... {len(campaigns) - show} more campaign(s)")
            typer.echo("")
        led = {e.estimate_id for e in totals}
        forecasts = [e for e in report.estimates if e.is_prediction and e.estimate_id not in led]
        answers = sum(not e.is_prediction for e in report.estimates)
        typer.echo(
            f"as of {report.as_of}   {len(forecasts)} forecasts, {answers} segment "
            f"answers, {len(report.recommendations)} recommendation(s); "
            f"{report.newly_logged} newly logged"
        )
        for issue in report.quality.issues:
            typer.echo(f"  {issue.severity.value}: {issue.detail}")
        printed_with_totals = {e.analysis for e in totals}
        for analysis in dict.fromkeys(c.analysis for c in report.capabilities):
            if analysis.key in printed_with_totals:
                continue
            own = [e for e in forecasts if e.analysis == analysis.key]
            if not own:
                unmet = dict.fromkeys(
                    u for c in report.capabilities if c.analysis == analysis for u in c.unmet
                )
                typer.echo(f"  {analysis.title}: not available yet")
                for reason in unmet:
                    typer.echo(f"    {engine.say.unmet(reason)[0].text}")
                continue
            typer.echo(f"  {analysis.title}: {len(own)} forecast(s)")
            for est in own[:show]:
                headline = engine.say.headline(est).text
                typer.echo(f"    {est.estimate_id[:8]}  {headline}")
            if len(own) > show:
                typer.echo(f"    ... {len(own) - show} more")
    for rec in report.recommendations:
        typer.echo(f"  {rec.recommendation_id}  {rec.action}  [{rec.verdict}]")


@app.command("explain")
def explain_cmd(estimate_id: str, as_json: bool = JsonOpt) -> None:
    """Explain one logged answer in plain language."""
    with _friendly_errors(), _warehouse() as con:
        env = engine.explain_view(con, estimate_id)
    _emit(env, as_json)


@app.command("track-record")
def track_record_cmd(as_of: datetime | None = AsOf) -> None:
    """How earlier forecasts did once their outcome was known."""
    with _friendly_errors(), _warehouse() as con:
        rows = engine.track_record(con, as_of=_day(as_of))
        sized = engine.track_record(con, as_of=_day(as_of), by="size")
    if not rows:
        typer.echo("no forecast has been scored yet")
        return
    for head, table in (("made at", rows), ("size", sized)):
        if head == "size":
            typer.echo(
                "\nby size: the events each forecast expected (conversions, or clicks "
                "for click rate)"
            )
        w = max(8, *(len(r.stratum) for r in table))
        typer.echo(
            f"{'analysis':<28} {head:<{w}} {'n':>6}  in range (target)  "
            "median error: engine / uncorrected / " + " / ".join(table[0].median_ape_baselines)
        )
        for r in table:
            base = " / ".join(f"{v:.0%}" for v in r.median_ape_baselines.values())
            typer.echo(
                f"{r.analysis!s:<28} {r.stratum:<{w}} {r.n:>6}  {r.coverage:>5.0%} "
                f"(raw {r.coverage_raw:.0%}, {r.nominal:.0%})   "
                f"{r.median_ape_corrected:.0%} / {r.median_ape_raw:.0%} / {base}"
            )


@app.command("brief")
def brief_cmd(
    as_of: datetime | None = AsOf,
    limit: int = typer.Option(5, help="Recommendations to show; the rest are counted."),
) -> None:
    """The day's recommendations, best first, and how approved ones turned out."""
    with _friendly_errors(), _warehouse() as con:
        typer.echo("\n".join(engine.brief_lines(engine.brief(con, as_of=_day(as_of), limit=limit))))


@app.command("changes")
def changes_cmd(
    since: datetime | None = typer.Option(
        None,
        "--since",
        formats=["%Y-%m-%d"],
        help="First day of the period to explain; it is compared with as many days before. "
        "Default: the last 7 days.",
    ),
    as_of: datetime | None = AsOf,
    show: int = typer.Option(10, help="Campaigns to print."),
) -> None:
    """What changed against the period before, whether it is real, and where it came from."""
    with _friendly_errors(), _warehouse() as con:
        report = engine.changes(con, as_of=_day(as_of), since=_day(since))
    if not report.campaigns:
        typer.echo("no change to report")
        for reason in report.unmet:
            typer.echo(f"  {engine.say.unmet(reason)[0].text}")
        return
    for line in report.summary:
        typer.echo(line)
    for change in report.campaigns[:show]:
        typer.echo(f"  {change.estimate.estimate_id[:8]}  {change.headline}")
        for step in change.path:
            typer.echo(f"            {step}")
    if len(report.campaigns) > show:
        typer.echo(f"  ... {len(report.campaigns) - show} more campaign(s)")


@recommend_app.command("approve")
def recommend_approve(recommendation_id: str, note: str | None = typer.Option(None)) -> None:
    """Approve a recommendation from the latest run."""
    _decide(recommendation_id, "approved", note)


@recommend_app.command("reject")
def recommend_reject(recommendation_id: str, note: str | None = typer.Option(None)) -> None:
    """Reject a recommendation from the latest run."""
    _decide(recommendation_id, "rejected", note)


def _decide(recommendation_id: str, verdict: str, note: str | None) -> None:
    with _friendly_errors(), _warehouse() as con:
        rec = engine.decide(con, recommendation_id, verdict, note=note)  # type: ignore[arg-type]
    typer.echo(f"{rec.recommendation_id}  {rec.action}  [{rec.verdict}]")


@app.command()
def build() -> None:
    """Create staging views and mart tables from whatever raw data is loaded."""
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
    con = connect()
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
    limit: int = typer.Option(500_000, help="Reservoir sample size."),
) -> None:
    """Hashed logistic-regression CTR baseline on marts.fct_ctr_events."""
    from adperf.analysis.ctr_baseline import run_on_warehouse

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
    limit: int = typer.Option(200_000),
) -> None:
    """Two-model or S-learner uplift baseline, scored by the Qini coefficient."""
    from adperf.analysis.uplift_qini import evaluate_uplift, load_uplift_frame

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
