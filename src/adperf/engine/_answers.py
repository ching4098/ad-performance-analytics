from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

import adperf
from adperf.contract.types import (
    CONTRACT_VERSION,
    BriefPayload,
    CapabilitiesPayload,
    ChangesPayload,
    Envelope,
    Rec,
    RunPayload,
    TrackRecordPayload,
)

from . import _ledger
from ._analyses import ANALYSES
from ._brief import brief
from ._change_report import changes
from ._changes import ChangeDetection
from ._ledger import ensure_schema
from ._run import run
from ._views import brief_view, capabilities_view, changes_view, run_view, track_record_view

if TYPE_CHECKING:
    import duckdb

E = TypeVar("E", bound=Envelope)  # type: ignore[type-arg]


@dataclass(frozen=True)
class Revision:
    data: str
    decisions: str


def revision(con: duckdb.DuckDBPyConnection, q: Question) -> Revision:
    only = "" if q.estimates is None else " AND list_contains(?, split_part(analysis, '@', 1))"
    until = "" if q.as_of is None else " AND as_of <= ?"
    args: list[object] = [] if q.estimates is None else [list(q.estimates)]
    args += [] if q.as_of is None else [q.as_of]
    row = con.execute(
        f"""
        SELECT (SELECT count(*) FROM raw.upload_delivery),
               (SELECT count(*) FROM engine.estimates WHERE TRUE{only}{until}),
               (SELECT coalesce(string_agg(upload_id || ':' || rows, ',' ORDER BY upload_id), '')
                FROM engine.uploads),
               (SELECT coalesce(string_agg(
                           recommendation_id || ':' || verdict || ':' || decided_at,
                           ',' ORDER BY recommendation_id), '')
                FROM engine.decisions)
        """,
        args,
    ).fetchone()
    assert row is not None
    return Revision(_digest(*row[:3]), _digest(row[3]))


def _digest(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


@lru_cache(maxsize=1)
def _source_fingerprint() -> str:
    root = Path(__file__).resolve().parent.parent
    files = sorted((*root.glob("engine/*.py"), *root.glob("contract/*.py")))
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


@dataclass(frozen=True)
class Question:
    command: str
    as_of: date | None = None
    params: str = ""
    analyses: tuple[str, ...] = ()
    estimates: tuple[str, ...] | None = ()
    uses_decisions: bool = False

    @property
    def code(self) -> str:
        return _digest(adperf.__version__, CONTRACT_VERSION, _source_fingerprint())

    @property
    def identity(self) -> str:
        return _digest(self.command, str(self.as_of), self.params, self.analyses, self.code)

    def key(self, rev: Revision) -> str:
        return _digest(self.identity, rev.data, rev.decisions if self.uses_decisions else "")


def _answer(
    con: duckdb.DuckDBPyConnection,
    q: Question,
    model: type[E],
    compute: Callable[[], E],
    *,
    stored: Callable[[E], E] = lambda e: e,
) -> E:
    ensure_schema(con)
    row = con.execute(
        "SELECT payload FROM engine.answers WHERE cache_key = ?", [q.key(revision(con, q))]
    ).fetchone()
    if row is not None:
        return model.model_validate_json(row[0])
    env = compute()
    rev = revision(con, q)
    key = q.key(rev)
    con.execute(
        "DELETE FROM engine.answers WHERE code <> ? OR (identity = ? AND cache_key <> ?)",
        [q.code, q.identity, key],
    )
    con.execute(
        "INSERT OR REPLACE INTO engine.answers (cache_key, command, identity, code, payload) "
        "VALUES (?, ?, ?, ?, ?)",
        [key, q.command, q.identity, q.code, stored(env).model_dump_json()],
    )
    return env


def _analyses() -> tuple[str, ...]:
    return tuple(str(a.key) for a in ANALYSES)


def _analysis_names() -> tuple[str, ...]:
    return tuple(dict.fromkeys(a.key.name for a in ANALYSES))


def answer_run(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None, show: int = 10
) -> Envelope[RunPayload]:
    q = Question("run", as_of, f"show={show}", _analyses(), _analysis_names())

    def compute() -> Envelope[RunPayload]:
        return run_view(run(con, as_of=as_of), show=show)

    def repeat(env: Envelope[RunPayload]) -> Envelope[RunPayload]:
        return env.model_copy(update={"data": env.data.model_copy(update={"newly_logged": 0})})

    env = _answer(con, q, Envelope[RunPayload], compute, stored=repeat)
    verdicts = _ledger.decisions(con)
    recs: list[Rec] = [
        r.model_copy(update={"verdict": verdicts.get(r.recommendation_id, "pending")})
        for r in env.data.recommendations
    ]
    return env.model_copy(update={"data": env.data.model_copy(update={"recommendations": recs})})


def answer_track_record(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[TrackRecordPayload]:
    return _answer(
        con,
        Question("track-record", as_of, estimates=None),
        Envelope[TrackRecordPayload],
        lambda: track_record_view(con, as_of=as_of),
    )


def answer_capabilities(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[CapabilitiesPayload]:
    return _answer(
        con,
        Question("capabilities", as_of, analyses=_analyses()),
        Envelope[CapabilitiesPayload],
        lambda: capabilities_view(con, as_of=as_of),
    )


def answer_brief(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None, limit: int = 5
) -> Envelope[BriefPayload]:
    return _answer(
        con,
        Question("brief", as_of, f"limit={limit}", estimates=None, uses_decisions=True),
        Envelope[BriefPayload],
        lambda: brief_view(brief(con, as_of=as_of, limit=limit)),
    )


def answer_changes(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None, since: date | None = None
) -> Envelope[ChangesPayload]:
    return _answer(
        con,
        Question("changes", as_of, f"since={since}", (str(ChangeDetection().key),), ("change",)),
        Envelope[ChangesPayload],
        lambda: changes_view(changes(con, as_of=as_of, since=since)),
    )
