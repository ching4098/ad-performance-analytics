"""Run the staging and mart SQL in `adperf/sql/`.

Each file may start with directives:
  -- requires: raw.a, raw.b          run only if every relation exists
  -- requires_any: staging.x, ...    run if at least one exists; `{{ union_all }}` in the
                                     body becomes a UNION ALL BY NAME over those that do
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources
from importlib.abc import Traversable
from typing import Literal

import duckdb

from adperf.warehouse import table_exists

_DIRECTIVE = re.compile(r"^--\s*(requires|requires_any):\s*(.+)$", re.MULTILINE)
_UNION = re.compile(r"\{\{\s*union_all\s*\}\}")
LAYERS = ("staging", "marts")


@dataclass(frozen=True)
class StepResult:
    name: str
    status: Literal["ok", "skipped", "error"]
    detail: str = ""


def sql_files() -> list[tuple[str, Traversable]]:
    """(name, file) pairs: staging first, then marts, alphabetical within a layer."""
    root = resources.files("adperf.sql")
    out: list[tuple[str, Traversable]] = []
    for layer in LAYERS:
        files = [f for f in (root / layer).iterdir() if f.name.endswith(".sql")]
        out.extend((f"{layer}/{f.name}", f) for f in sorted(files, key=lambda f: f.name))
    return out


def _relations(text: str) -> list[str]:
    return [r.strip() for r in text.split(",") if r.strip()]


def render(con: duckdb.DuckDBPyConnection, sql: str) -> tuple[str | None, str]:
    """Resolve directives. Returns (sql to run or None to skip, reason)."""
    directives = {k: _relations(v) for k, v in _DIRECTIVE.findall(sql)}
    missing = [r for r in directives.get("requires", []) if not table_exists(con, r)]
    if missing:
        return None, f"missing {', '.join(missing)}"
    if "requires_any" in directives:
        present = [r for r in directives["requires_any"] if table_exists(con, r)]
        if not present:
            return None, "none of " + ", ".join(directives["requires_any"])
        union = "\nUNION ALL BY NAME\n".join(f"SELECT * FROM {r}" for r in present)
        sql = _UNION.sub(union, sql)
    return sql, ""


def run_build(con: duckdb.DuckDBPyConnection) -> list[StepResult]:
    results: list[StepResult] = []
    for name, f in sql_files():
        sql, reason = render(con, f.read_text(encoding="utf-8"))
        if sql is None:
            results.append(StepResult(name, "skipped", reason))
            continue
        try:
            con.execute(sql)
        except duckdb.Error as exc:
            results.append(StepResult(name, "error", str(exc).splitlines()[0]))
            continue
        results.append(StepResult(name, "ok"))
    return results
