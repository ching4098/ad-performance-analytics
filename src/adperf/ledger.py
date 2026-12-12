from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import duckdb

from adperf.config import Settings, get_settings
from adperf.duck import open_duckdb
from adperf.engine import ensure_schema
from adperf.sqlsafe import quote_literal

MOVED_TABLES = (
    "raw.upload_delivery",
    "main._load_log",
    "engine.uploads",
    "engine.upload_events",
    "engine.estimates",
    "engine.score_memo",
    "engine.decisions",
)


class LedgerError(ValueError):
    pass


class LedgerInUse(LedgerError):
    pass


LOCK_TEXT = ("already open in", "being used by another process", "Could not set lock")


def connect_ledger(
    path: Path | None = None,
    *,
    settings: Settings | None = None,
    announce: Callable[[str], None] | None = None,
) -> duckdb.DuckDBPyConnection:
    s = settings or get_settings()
    if path is None:
        path = s.ledger
        if not path.exists() and s.warehouse.exists():
            moved = _move_from_warehouse(s.warehouse, path)
            if moved and announce:
                announce(f"ledger: moved your uploads and answers to {path.resolve()}")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        con = open_duckdb(path)
    except duckdb.IOException as exc:
        if any(text in str(exc) for text in LOCK_TEXT):
            raise LedgerInUse(f"the ledger {path} is in use by another process") from exc
        raise
    try:
        ensure_schema(con)
    except BaseException:
        con.close()
        raise
    return con


def _move_from_warehouse(warehouse: Path, ledger: Path) -> bool:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    partial = ledger.with_name(ledger.name + ".partial")
    for stale in (partial, partial.with_name(partial.name + ".wal")):
        stale.unlink(missing_ok=True)
    con = open_duckdb(partial)
    try:
        ensure_schema(con)
        copied = _copy_rows(con, warehouse)
    except BaseException:
        con.close()
        partial.unlink(missing_ok=True)
        raise
    con.close()
    os.replace(partial, ledger)
    return copied


def _copy_rows(con: duckdb.DuckDBPyConnection, warehouse: Path) -> bool:
    try:
        con.execute(f"ATTACH {quote_literal(str(warehouse))} AS research (READ_ONLY)")
    except duckdb.IOException as exc:
        raise LedgerError(
            f"{warehouse} is open in another process; close it once so the ledger can be "
            f"moved out of it"
        ) from exc
    copied = False
    for table in MOVED_TABLES:
        schema, name = table.split(".")
        present = con.execute(
            "SELECT count(*) FROM duckdb_tables() "
            "WHERE database_name = 'research' AND schema_name = ? AND table_name = ?",
            [schema, name],
        ).fetchone()
        if not present or not present[0]:
            continue
        where = " WHERE table_name = 'raw.upload_delivery'" if name == "_load_log" else ""
        con.execute(f"INSERT INTO {table} BY NAME SELECT * FROM research.{table}{where}")
        count = con.execute(f"SELECT count(*) FROM {table}").fetchone()
        copied = copied or bool(count and count[0] and name != "_load_log")
    con.execute("DETACH research")
    return copied
