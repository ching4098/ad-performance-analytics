"""`adperf` command line."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import typer

from adperf.build import run_build
from adperf.config import get_settings
from adperf.http import HttpError
from adperf.mapping import PLATFORMS, MappingError
from adperf.sources.base import Source, SourceError, all_sources, get_source
from adperf.warehouse import LoadResult, connect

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
def load(name: str, option: list[str] | None = OptionsArg) -> None:
    """Load every landed file of a source into raw.* (already-loaded files are skipped)."""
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
) -> None:
    """Map an ad platform export to the unified schema and load it."""
    with _friendly_errors():
        src = get_source(
            "upload_csv",
            file=str(file),
            platform=platform,
            currency=currency,
            mapping=str(mapping) if mapping else None,
        )
        files = src.fetch(src.settings.landing_dir(src.name))
        con = connect(settings=src.settings)
        try:
            results = src.load(con, files)
        finally:
            con.close()
    result = src.last_result  # type: ignore[attr-defined]
    if result is not None:
        typer.echo("matched columns:")
        for target, header in result.matched.items():
            typer.echo(f"  {target:<17} <- {header}")
        if result.dropped_rows:
            typer.echo(f"dropped {result.dropped_rows} total/undated row(s)")
    _report_loads(results)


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


if __name__ == "__main__":
    app()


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
