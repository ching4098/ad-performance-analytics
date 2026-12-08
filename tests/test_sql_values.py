from __future__ import annotations

import duckdb
import pytest
from typer.testing import CliRunner

from adperf.commands import app
from adperf.loading import load_parquet
from adperf.sqlsafe import MAX_SAMPLE_ROWS, quote_ident, quote_literal, sample_clause
from adperf.warehouse import connect

runner = CliRunner()


@pytest.fixture
def seeded(settings):
    con = connect(settings=settings)
    con.execute("CREATE TABLE main.canary AS SELECT 1 AS v")
    con.execute(
        "CREATE TABLE staging.stg_uplift_hillstrom AS "
        "SELECT 'hillstrom' AS dataset, i AS unit_id, i % 2 AS treatment, i * 1.5 AS f1, "
        "i % 3 AS visit FROM range(300) t(i)"
    )
    con.execute(
        "CREATE TABLE marts.fct_uplift AS SELECT 'hillstrom' AS dataset, 'visit' AS outcome_name"
    )
    con.execute(
        "CREATE TABLE marts.fct_ctr_events AS "
        "SELECT 'avazu_x1' AS dataset, 1 AS label, 'a' AS split, ['x'] AS features"
    )
    con.close()
    return settings


def _canary_intact(settings) -> bool:
    con = duckdb.connect(str(settings.warehouse), read_only=True)
    try:
        row = con.execute("SELECT count(*) FROM main.canary").fetchone()
    finally:
        con.close()
    return bool(row and row[0] == 1)


def _refused(args: list[str], text: str) -> None:
    result = runner.invoke(app, args)
    assert result.exit_code != 0
    assert not isinstance(result.exception, duckdb.Error)
    assert "Traceback" not in result.output
    assert text in result.output


@pytest.mark.parametrize(
    ("args", "text"),
    [
        (["analyze", "uplift", "--outcome", "visit; DROP TABLE main.canary"], "outcomes are"),
        (["analyze", "uplift", "--dataset", "hillstrom; DROP TABLE main.canary; --"], "unknown"),
        (["analyze", "uplift", "--dataset", "x", "--outcome", "visit"], "unknown uplift dataset"),
        (["analyze", "uplift", "--limit", "-1"], "limit must be"),
        (["analyze", "uplift", "--limit", "0"], "limit must be"),
        (["analyze", "uplift", "--limit", "99999999999999999999"], "limit must be"),
        (["analyze", "ctr", "--limit", "-1"], "limit must be"),
        (["analyze", "ctr", "--limit", "99999999999999999999"], "limit must be"),
        (["analyze", "ctr", "--dataset", "x' OR '1'='1"], "no rows for dataset"),
    ],
)
def test_analyze_refuses_bad_values_and_runs_nothing(seeded, args, text):
    _refused(args, text)
    assert _canary_intact(seeded)


def test_query_is_read_only(seeded):
    result = runner.invoke(app, ["query", "CREATE TABLE main.written AS SELECT 1"])
    assert result.exit_code == 1
    result = runner.invoke(app, ["query", "DROP TABLE main.canary"])
    assert result.exit_code == 1
    assert _canary_intact(seeded)
    result = runner.invoke(app, ["query", "SELECT v FROM main.canary"])
    assert result.exit_code == 0


def test_query_without_a_warehouse_is_refused(settings):
    result = runner.invoke(app, ["query", "SELECT 1"])
    assert result.exit_code == 1
    assert "no warehouse" in result.output
    assert not settings.warehouse.exists()


def test_parquet_column_name_is_data_not_sql(settings, tmp_path):
    con = connect(settings=settings)
    con.execute("CREATE TABLE raw.t AS SELECT 1 AS a")
    marker = tmp_path / "pwned.txt"
    name = f"x\" INT; COPY (SELECT 42) TO '{marker.as_posix()}'; --"
    src = tmp_path / "evil.parquet"
    duckdb.connect().execute(
        f"COPY (SELECT 1 AS a, 2 AS {quote_ident(name)}) TO {quote_literal(src.as_posix())} "
        "(FORMAT parquet)"
    )
    result = load_parquet(con, source="s", table="raw.t", path=src)
    columns = {r[0] for r in con.execute("DESCRIBE raw.t").fetchall()}
    con.close()
    assert result.rows == 1
    assert name in columns
    assert not marker.exists()


def test_sample_clause_takes_only_bounded_whole_numbers():
    assert sample_clause(5, 2) == " USING SAMPLE reservoir(5 ROWS) REPEATABLE (2)"
    for bad in (0, -1, MAX_SAMPLE_ROWS + 1, True, "5", 2.5):
        with pytest.raises(ValueError, match="limit must be"):
            sample_clause(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="seed must be"):
        sample_clause(5, -1)


def test_quoting_doubles_the_delimiter():
    assert quote_literal("a'b") == "'a''b'"
    assert quote_ident('a"b') == '"a""b"'
