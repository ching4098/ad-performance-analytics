from __future__ import annotations

from pathlib import Path

import duckdb

from adperf.config import Settings, get_settings
from adperf.duck import open_duckdb
from adperf.engine import ensure_delivery_table
from adperf.loading import LOAD_LOG_DDL, qualified

SCHEMAS = ("raw", "staging", "marts")


def connect(
    path: Path | None = None, *, settings: Settings | None = None
) -> duckdb.DuckDBPyConnection:
    path = path or (settings or get_settings()).warehouse
    path.parent.mkdir(parents=True, exist_ok=True)
    con = open_duckdb(path)
    init_warehouse(con)
    return con


def init_warehouse(con: duckdb.DuckDBPyConnection) -> None:
    for schema in SCHEMAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    con.execute(LOAD_LOG_DDL)
    ensure_delivery_table(con)


def table_exists(con: duckdb.DuckDBPyConnection, name: str) -> bool:
    schema, table = qualified(name)
    row = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0])
