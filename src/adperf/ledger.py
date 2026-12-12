from __future__ import annotations

import os
import threading
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from pathlib import Path

import duckdb

from adperf.config import Settings
from adperf.contract.types import Code
from adperf.duck import open_duckdb
from adperf.engine import ensure_schema
from adperf.errors import NextStepKind, Refusal
from adperf.ledger_faults import refusal_for
from adperf.sqlsafe import quote_ident, quote_literal

MOVED_TABLES = (
    "raw.upload_delivery",
    "main._load_log",
    "engine.uploads",
    "engine.upload_events",
    "engine.estimates",
    "engine.score_memo",
    "engine.decisions",
)
OWNED_SCHEMAS = ("raw", "engine", "main")
HEADER_MAGIC = b"DUCK"
HEADER_MAGIC_AT = 8
HEADER_BYTES = 16
WRITERS: set[Path] = set()
WRITERS_GUARD = threading.Lock()


class Mode(StrEnum):
    read = "read"
    write = "write"


@dataclass(frozen=True)
class Ledger:
    con: duckdb.DuckDBPyConnection
    path: Path
    mode: Mode

    def close(self) -> None:
        try:
            self.con.close()
        finally:
            if self.mode is Mode.write:
                with WRITERS_GUARD:
                    WRITERS.discard(self.path)


def open_ledger(
    settings: Settings,
    mode: Mode,
    *,
    path: Path | None = None,
    announce: Callable[[str], None] | None = None,
) -> Ledger:
    target = (path or settings.ledger).resolve()
    _make_folder(target)
    if path is None and not target.exists() and settings.warehouse.exists():
        try:
            moved = _move_from_warehouse(settings.warehouse, target)
        except (OSError, duckdb.Error) as exc:
            raise (refusal_for(exc, target) or _damaged(settings, target, exc)) from exc
        if moved and announce:
            announce(f"ledger: moved your uploads and answers to {target}")
    _inspect_file(settings, target)
    _claim(mode, target)
    try:
        con = open_duckdb(target)
    except duckdb.Error as exc:
        _release(mode, target)
        raise _refusal(settings, target, exc) from exc
    try:
        _refuse_foreign(settings, con, target)
        ensure_schema(con)
        _refuse_misshapen(settings, con, target)
        _read_every_table(con)
    except (OSError, duckdb.Error) as exc:
        con.close()
        _release(mode, target)
        raise _refusal(settings, target, exc) from exc
    except BaseException:
        con.close()
        _release(mode, target)
        raise
    return Ledger(con, target, mode)


def _claim(mode: Mode, target: Path) -> None:
    if mode is not Mode.write:
        return
    with WRITERS_GUARD:
        if target in WRITERS:
            raise Refusal(
                Code.ledger_locked, f"The ledger {target} is being written by another command."
            )
        WRITERS.add(target)


def _release(mode: Mode, target: Path) -> None:
    if mode is Mode.write:
        with WRITERS_GUARD:
            WRITERS.discard(target)


def _make_folder(target: Path) -> None:
    folder = target.parent
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fault = None if isinstance(exc, FileExistsError | NotADirectoryError) else refusal_for(exc)
        if fault is not None:
            raise fault from exc
        raise Refusal(
            Code.ledger_missing,
            text=f"The data folder {folder} cannot be used, and adperf cannot create it.",
            step=NextStepKind.make_writable,
        ) from exc


def _inspect_file(settings: Settings, target: Path) -> None:
    if target.is_dir():
        raise _damaged(settings, target, "is a folder, not a ledger file")
    if not target.exists():
        return
    try:
        with target.open("rb") as handle:
            head = handle.read(HEADER_BYTES)
    except OSError:
        return
    if head[HEADER_MAGIC_AT : HEADER_MAGIC_AT + len(HEADER_MAGIC)] != HEADER_MAGIC:
        raise _damaged(settings, target, "is not a ledger file")


def _damaged(settings: Settings, target: Path, why: BaseException | str) -> Refusal:
    reason = why if isinstance(why, str) else "could not be read"
    originals = settings.raw_dir / "upload_csv"
    return Refusal(
        Code.ledger_corrupt,
        f"The ledger {target} {reason}. Your original exports are in {originals}.",
    )


def _refusal(settings: Settings, target: Path, exc: BaseException) -> Refusal:
    fault = refusal_for(exc, target)
    if fault is None or fault.code is Code.ledger_corrupt:
        return _damaged(settings, target, exc)
    if fault.code is Code.ledger_locked:
        return Refusal(Code.ledger_locked, f"The ledger {target} is in use by {_holder(settings)}.")
    return fault


def _holder(settings: Settings) -> str:
    from adperf.service import state

    try:
        running = state.read_info(settings)
    except Refusal:
        return "another process"
    return f"service pid {running.pid}" if running else "another process"


def _read_every_table(con: duckdb.DuckDBPyConnection) -> None:
    tables = con.execute(
        "SELECT schema_name, table_name FROM duckdb_tables() "
        "WHERE schema_name IN ('raw', 'engine') OR table_name = '_load_log'"
    ).fetchall()
    for schema, table in tables:
        named = f"{quote_ident(schema)}.{quote_ident(table)}"
        con.execute(f"SELECT * FROM {named} LIMIT 1").fetchall()


def _refuse_foreign(settings: Settings, con: duckdb.DuckDBPyConnection, target: Path) -> None:
    row = con.execute(
        "SELECT count(*), "
        "count(*) FILTER (WHERE schema_name IN ('raw', 'engine') OR table_name = '_load_log') "
        "FROM duckdb_tables()"
    ).fetchone()
    if row and row[0] and not row[1]:
        raise _damaged(settings, target, "holds tables that adperf did not write")


def _columns(con: duckdb.DuckDBPyConnection) -> set[tuple[str, str, str]]:
    marks = ", ".join(quote_literal(schema) for schema in OWNED_SCHEMAS)
    rows = con.execute(
        "SELECT table_schema, table_name, column_name FROM information_schema.columns "
        f"WHERE table_schema IN ({marks})"
    ).fetchall()
    return {(str(schema), str(table), str(column)) for schema, table, column in rows}


@lru_cache(maxsize=1)
def _expected_columns() -> frozenset[tuple[str, str, str]]:
    scratch = open_duckdb()
    try:
        ensure_schema(scratch)
        return frozenset(_columns(scratch))
    finally:
        scratch.close()


def _refuse_misshapen(settings: Settings, con: duckdb.DuckDBPyConnection, target: Path) -> None:
    missing = sorted(_expected_columns() - _columns(con))
    if missing:
        schema, table, column = missing[0]
        raise _damaged(settings, target, f"has no column {column} in {schema}.{table}")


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
        fault = refusal_for(exc, warehouse)
        if fault is None or fault.code is not Code.ledger_locked:
            raise
        raise Refusal(
            Code.ledger_locked,
            f"The research warehouse {warehouse} is open in another process; close it once so "
            f"the ledger can be moved out of it.",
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
