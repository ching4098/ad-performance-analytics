from __future__ import annotations

from pathlib import Path

import duckdb


def open_duckdb(
    path: Path | str | None = None, *, read_only: bool = False
) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(path) if path is not None else ":memory:", read_only=read_only)
    con.execute("SET enable_progress_bar = false")
    return con
