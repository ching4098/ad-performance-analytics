"""DuckDB warehouse: schemas, the `_load_log` lineage table and idempotent loads."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb

from adperf.config import Settings, get_settings

SCHEMAS = ("raw", "staging", "marts")
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

LOAD_LOG_DDL = """
CREATE TABLE IF NOT EXISTS main._load_log (
    source     VARCHAR NOT NULL,
    table_name VARCHAR NOT NULL,
    file       VARCHAR NOT NULL,
    rows       BIGINT NOT NULL,
    checksum   VARCHAR NOT NULL,
    loaded_at  TIMESTAMP NOT NULL DEFAULT current_timestamp,
    PRIMARY KEY (table_name, checksum)
)
"""


@dataclass(frozen=True)
class LoadResult:
    table: str
    file: Path
    rows: int
    skipped: bool


def connect(
    path: Path | None = None, *, settings: Settings | None = None
) -> duckdb.DuckDBPyConnection:
    """Open the warehouse, creating it and its schemas if needed."""
    path = path or (settings or get_settings()).warehouse
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    init_warehouse(con)
    return con


def init_warehouse(con: duckdb.DuckDBPyConnection) -> None:
    from adperf.engine import ensure_schema  # the engine imports this module

    for schema in SCHEMAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    con.execute(LOAD_LOG_DDL)
    ensure_schema(con)


def qualified(name: str, default_schema: str = "raw") -> tuple[str, str]:
    schema, _, table = name.rpartition(".")
    schema = schema or default_schema
    for part in (schema, table):
        if not _IDENT.match(part):
            raise ValueError(f"invalid identifier: {name!r}")
    return schema, table


def table_exists(con: duckdb.DuckDBPyConnection, name: str) -> bool:
    schema, table = qualified(name)
    row = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0])


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def is_loaded(con: duckdb.DuckDBPyConnection, table: str, checksum: str) -> bool:
    row = con.execute(
        "SELECT count(*) FROM main._load_log WHERE table_name = ? AND checksum = ?",
        [table, checksum],
    ).fetchone()
    return bool(row and row[0])


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def load_parquet(
    con: duckdb.DuckDBPyConnection,
    *,
    source: str,
    table: str,
    path: Path,
    extra: dict[str, str] | None = None,
) -> LoadResult:
    """Append a Parquet file to a raw table, once per checksum.

    Adds `_source_file`, `_loaded_at` and any `extra` constant columns. New columns in
    later files are added to the table, so schema drift between dumps does not break loads.
    """
    schema, name = qualified(table)
    fq = f"{schema}.{name}"
    checksum = file_checksum(path)
    if is_loaded(con, fq, checksum):
        return LoadResult(fq, path, 0, skipped=True)

    extras = {**(extra or {}), "_source_file": path.name}
    extra_sql = ", ".join(f"{_literal(v)} AS {k}" for k, v in extras.items() if _IDENT.match(k))
    select = (
        f"SELECT *, {extra_sql}, current_timestamp::TIMESTAMP AS _loaded_at "
        f"FROM read_parquet({_literal(str(path))})"
    )
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(f"CREATE TABLE IF NOT EXISTS {fq} AS {select} LIMIT 0")
        existing = {r[0] for r in con.execute(f"DESCRIBE {fq}").fetchall()}
        for col, col_type, *_ in con.execute(f"DESCRIBE {select}").fetchall():
            if col not in existing:
                con.execute(f'ALTER TABLE {fq} ADD COLUMN "{col}" {col_type}')
        before = _count(con, fq)
        con.execute(f"INSERT INTO {fq} BY NAME {select}")
        rows = _count(con, fq) - before
        con.execute(
            "INSERT INTO main._load_log (source, table_name, file, rows, checksum) "
            "VALUES (?, ?, ?, ?, ?)",
            [source, fq, str(path), rows, checksum],
        )
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return LoadResult(fq, path, rows, skipped=False)


def _count(con: duckdb.DuckDBPyConnection, fq: str) -> int:
    row = con.execute(f"SELECT count(*) FROM {fq}").fetchone()
    return int(row[0]) if row else 0
