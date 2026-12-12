from __future__ import annotations

import hashlib
import json
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from adperf.contract.types import Code
from adperf.errors import AllRetracted, EmptyLedger, Refusal
from adperf.loading import LOAD_LOG_DDL, load_parquet

from ._calibration import SIZE_BANDS, SIZE_EDGES, UNKNOWN_SIZE, ScoreTable
from ._types import (
    ALL_RETRACTED_TEXT,
    NO_UPLOADS_TEXT,
    AnalysisKey,
    Breakdown,
    CalibrationUsed,
    Commitment,
    Entity,
    EntityLevel,
    Estimate,
    Evidence,
    Finding,
    Flag,
    Interval,
    Metric,
    QualityReport,
    Score,
    Segment,
    Step,
    Subject,
    Target,
)

if TYPE_CHECKING:
    import duckdb
    import pandas as pd

    from ._capability import Analysis, Scope


ColumnRole = Literal["key", "label", "time", "measure"]
DELIVERY_SCHEMA: tuple[tuple[str, str, ColumnRole], ...] = (
    ("date", "DATE", "key"),
    ("platform", "VARCHAR", "key"),
    ("account_id", "VARCHAR", "key"),
    ("campaign_id", "VARCHAR", "key"),
    ("campaign_name", "VARCHAR", "label"),
    ("ad_id", "VARCHAR", "key"),
    ("ad_name", "VARCHAR", "label"),
    ("breakdown", "VARCHAR", "key"),
    ("segment", "VARCHAR", "key"),
    ("known_at", "DATE", "time"),
    ("upload_id", "VARCHAR", "label"),
    ("currency", "VARCHAR", "label"),
    ("impressions", "DOUBLE", "measure"),
    ("clicks", "DOUBLE", "measure"),
    ("spend", "DOUBLE", "measure"),
    ("conversions", "DOUBLE", "measure"),
    ("conversion_value", "DOUBLE", "measure"),
    ("video_views", "DOUBLE", "measure"),
    ("video_p25", "DOUBLE", "measure"),
    ("video_p50", "DOUBLE", "measure"),
    ("video_p75", "DOUBLE", "measure"),
    ("video_p100", "DOUBLE", "measure"),
)
COLUMNS = tuple(c for c, _, _ in DELIVERY_SCHEMA)
MEASURES = tuple(c for c, _, role in DELIVERY_SCHEMA if role == "measure")
_NEW_COLUMNS = ("breakdown", "segment", "known_at", "upload_id")

_RAW_DDL = (
    "CREATE TABLE IF NOT EXISTS raw.upload_delivery ("
    + ", ".join(f"{c} {t}" for c, t, _ in DELIVERY_SCHEMA)
    + ", _source_file VARCHAR, _loaded_at TIMESTAMP)"
)

_DDL = """
CREATE SCHEMA IF NOT EXISTS engine;

CREATE TABLE IF NOT EXISTS engine.uploads (
    upload_id    VARCHAR PRIMARY KEY,
    known_at     DATE    NOT NULL,
    platform     VARCHAR NOT NULL,
    breakdown    VARCHAR NOT NULL,
    source_file  VARCHAR NOT NULL,
    rows         BIGINT  NOT NULL,
    date_min     DATE,
    date_max     DATE,
    matched      JSON    NOT NULL,
    quality      JSON    NOT NULL
);

CREATE TABLE IF NOT EXISTS engine.upload_events (
    seq        BIGINT  PRIMARY KEY,
    upload_id  VARCHAR NOT NULL,
    event      VARCHAR NOT NULL CHECK (event IN ('retracted', 'restored')),
    "at"       DATE    NOT NULL
);

CREATE OR REPLACE MACRO engine.retracted_on(d) AS TABLE
SELECT upload_id FROM (
    SELECT upload_id, arg_max(event, seq) AS event FROM engine.upload_events
    WHERE "at" <= d GROUP BY upload_id)
WHERE event = 'retracted';

DROP VIEW IF EXISTS engine.observations;

CREATE OR REPLACE VIEW engine.delivery_rows AS
SELECT platform,
       coalesce(account_id, '')                  AS account_key,
       coalesce(campaign_id, campaign_name, '')  AS campaign_key,
       coalesce(ad_id, ad_name, '')              AS ad_key,
       coalesce(breakdown, '')                   AS breakdown,
       coalesce(segment, '')                     AS segment,
       CAST(date AS DATE)                        AS date,
       coalesce(known_at, CAST(_loaded_at AS DATE)) AS known_at,
       _loaded_at, coalesce(upload_id, _source_file) AS upload_id,
       campaign_name, ad_name, currency,
       {measures}
FROM raw.upload_delivery;

CREATE OR REPLACE MACRO engine.observations(d) AS TABLE
SELECT * FROM engine.delivery_rows o
WHERE o.known_at <= d
  AND NOT EXISTS (SELECT 1 FROM engine.retracted_on(d) r WHERE r.upload_id = o.upload_id);

CREATE OR REPLACE MACRO engine.delivery_as_of(d) AS TABLE
SELECT * FROM engine.observations(d)
QUALIFY row_number() OVER (
    PARTITION BY platform, account_key, campaign_key, ad_key, breakdown, segment, date
    ORDER BY known_at DESC, _loaded_at DESC) = 1;

CREATE TABLE IF NOT EXISTS engine.estimates (
    estimate_id   VARCHAR PRIMARY KEY,
    estimate_key  VARCHAR NOT NULL UNIQUE,
    analysis      VARCHAR NOT NULL,
    as_of         DATE    NOT NULL,
    snapshot_id   VARCHAR NOT NULL,
    platform VARCHAR NOT NULL, account_key VARCHAR NOT NULL,
    level VARCHAR NOT NULL, entity_key VARCHAR NOT NULL, entity_name VARCHAR,
    breakdown VARCHAR NOT NULL, segment VARCHAR NOT NULL,
    metric        VARCHAR NOT NULL,
    rank          INTEGER,
    raw_point DOUBLE NOT NULL, raw_lo DOUBLE NOT NULL, raw_hi DOUBLE NOT NULL,
    point DOUBLE NOT NULL, lo DOUBLE NOT NULL, hi DOUBLE NOT NULL,
    interval_level DOUBLE NOT NULL,
    cal_bias DOUBLE NOT NULL, cal_widen DOUBLE NOT NULL,
    cal_n_scored INTEGER NOT NULL, cal_coverage_before DOUBLE,
    flags         VARCHAR[] NOT NULL,
    evidence      JSON NOT NULL,
    t_date_from DATE, t_date_to DATE, t_resolves_on DATE,
    baselines MAP(VARCHAR, DOUBLE), stratum VARCHAR,
    events        DOUBLE,
    logged_at    TIMESTAMP NOT NULL DEFAULT current_timestamp,
    CHECK ((t_resolves_on IS NULL) = (baselines IS NULL)),
    CHECK ((t_resolves_on IS NULL) = (stratum IS NULL)),
    CHECK (baselines IS NULL OR map_contains(baselines, 'naive')),
    CHECK (t_resolves_on IS NULL OR t_resolves_on > as_of)
);

CREATE TABLE IF NOT EXISTS engine.score_memo (
    estimate_id  VARCHAR NOT NULL,
    inputs       VARCHAR NOT NULL,
    cut          VARCHAR NOT NULL,
    resolved_on  DATE    NOT NULL,
    actual       DOUBLE,
    PRIMARY KEY (estimate_id, inputs, cut)
);

CREATE TABLE IF NOT EXISTS engine.answers (
    cache_key   VARCHAR PRIMARY KEY,
    command     VARCHAR NOT NULL,
    identity    VARCHAR NOT NULL,
    code        VARCHAR NOT NULL,
    payload     VARCHAR NOT NULL,
    stored_at   TIMESTAMP NOT NULL DEFAULT current_timestamp
);

CREATE TABLE IF NOT EXISTS engine.decisions (
    recommendation_id VARCHAR PRIMARY KEY,
    verdict     VARCHAR NOT NULL CHECK (verdict IN ('approved', 'rejected')),
    action      VARCHAR NOT NULL,
    basis       VARCHAR[] NOT NULL,
    note        VARCHAR,
    decided_at  TIMESTAMP NOT NULL DEFAULT current_timestamp
);
""".replace("{measures}", ",\n       ".join(f"CAST({m} AS DOUBLE) AS {m}" for m in MEASURES))


def ensure_delivery_table(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(LOAD_LOG_DDL)
    con.execute(_RAW_DDL)
    types = {c: t for c, t, _ in DELIVERY_SCHEMA}
    for col in (*_NEW_COLUMNS, "_source_file"):
        col_type = types.get(col, "VARCHAR")
        con.execute(f"ALTER TABLE raw.upload_delivery ADD COLUMN IF NOT EXISTS {col} {col_type}")


_ALTERS = ("ALTER TABLE engine.estimates ADD COLUMN IF NOT EXISTS events DOUBLE",)


def _schema_stamp() -> str:
    text = _RAW_DDL + _DDL + "|".join(_NEW_COLUMNS) + "|".join(_ALTERS)
    digest = hashlib.sha256(text.encode()).hexdigest()
    return f"adperf-schema:{digest[:16]}"


def _stamped(con: duckdb.DuckDBPyConnection, stamp: str) -> bool:
    row = con.execute(
        "SELECT comment FROM duckdb_tables() "
        "WHERE schema_name = 'engine' AND table_name = 'answers'"
    ).fetchone()
    return row is not None and row[0] == stamp


def ensure_schema(con: duckdb.DuckDBPyConnection) -> None:
    stamp = _schema_stamp()
    if _stamped(con, stamp):
        return
    ensure_delivery_table(con)
    con.execute(_DDL)
    for statement in _ALTERS:
        con.execute(statement)
    con.execute(f"COMMENT ON TABLE engine.answers IS '{stamp}'")


def append_upload(
    con: duckdb.DuckDBPyConnection,
    *,
    frame: pd.DataFrame,
    breakdown: Breakdown,
    known_at: date,
    upload_id: str,
    platform: str,
    source_file: str,
    matched: dict[str, str],
    quality: QualityReport,
) -> int:
    import pandas as pd

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"upload_delivery__{upload_id}.parquet"
        frame.loc[:, list(COLUMNS)].to_parquet(path, index=False)
        result = load_parquet(con, source="engine", table="raw.upload_delivery", path=path)
    dates = pd.to_datetime(frame["date"])
    con.execute(
        "INSERT OR REPLACE INTO engine.uploads VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            upload_id,
            known_at,
            platform,
            breakdown.key,
            source_file,
            len(frame),
            dates.min().date() if len(frame) else None,
            dates.max().date() if len(frame) else None,
            json.dumps(matched),
            quality.to_json(),
        ],
    )
    return result.rows


def append_estimates(con: duckdb.DuckDBPyConnection, estimates: list[Estimate]) -> tuple[int, int]:
    import pandas as pd

    if not estimates:
        return 0, 0
    df = pd.DataFrame([_to_row(e) for e in estimates])
    before = _count(con)
    drift_row = con.execute(
        "SELECT count(*) FROM df JOIN engine.estimates e USING (estimate_key) "
        "WHERE e.estimate_id <> df.estimate_id"
    ).fetchone()
    cols = [c for c in df.columns if c not in ("baseline_keys", "baseline_values")]
    con.execute(
        f"INSERT INTO engine.estimates ({', '.join(cols)}, baselines) "
        f"SELECT {', '.join(cols)}, CASE WHEN baseline_keys IS NULL THEN NULL "
        "ELSE map(baseline_keys, baseline_values) END FROM df "
        "WHERE estimate_key NOT IN (SELECT estimate_key FROM engine.estimates) "
        "QUALIFY row_number() OVER (PARTITION BY estimate_key) = 1"
    )
    return _count(con) - before, int(drift_row[0]) if drift_row else 0


def _count(con: duckdb.DuckDBPyConnection) -> int:
    row = con.execute("SELECT count(*) FROM engine.estimates").fetchone()
    return int(row[0]) if row else 0


_LATER_THAN_EVERY_DECISION = (
    "greatest(CAST(current_timestamp AS TIMESTAMP), max(decided_at) + INTERVAL 1 MICROSECOND)"
)


def record_decision(
    con: duckdb.DuckDBPyConnection,
    recommendation_id: str,
    verdict: str,
    action: str,
    basis: tuple[str, ...],
    note: str | None,
) -> None:
    con.execute(
        "INSERT OR REPLACE INTO engine.decisions "
        "(recommendation_id, verdict, action, basis, note, decided_at) "
        f"SELECT ?, ?, ?, ?, ?, {_LATER_THAN_EVERY_DECISION} FROM engine.decisions",
        [recommendation_id, verdict, action, list(basis), note],
    )


def clear_decision(con: duckdb.DuckDBPyConnection, recommendation_id: str) -> None:
    con.execute("DELETE FROM engine.decisions WHERE recommendation_id = ?", [recommendation_id])


def uploaded(con: duckdb.DuckDBPyConnection, upload_id: str) -> tuple[date, int]:
    row = con.execute(
        "SELECT known_at, rows FROM engine.uploads WHERE upload_id = ?", [upload_id]
    ).fetchone()
    if row is None:
        raise ValueError(f"no upload {upload_id!r} in the ledger")
    return row[0], int(row[1])


UploadState = Literal["live", "retracted"]
UploadEvent = Literal["retracted", "restored"]
_MOVES_TO: dict[UploadEvent, UploadState] = {"retracted": "retracted", "restored": "live"}


def upload_state(
    con: duckdb.DuckDBPyConnection, upload_id: str, *, on: date | None = None
) -> UploadState | None:
    row = con.execute(
        "SELECT (SELECT 1 FROM engine.uploads WHERE upload_id = $id), "
        "(SELECT arg_max(event, seq) FROM engine.upload_events "
        'WHERE upload_id = $id AND ($on IS NULL OR "at" <= $on))',
        {"id": upload_id, "on": on},
    ).fetchone()
    if row is None or row[0] is None:
        return None
    return "retracted" if row[1] == "retracted" else "live"


def move_upload(
    con: duckdb.DuckDBPyConnection, upload_id: str, event: UploadEvent, *, at: date
) -> bool:
    con.begin()
    try:
        state = upload_state(con, upload_id)
        if state is None:
            raise Refusal(
                Code.unknown_upload, f"No upload {upload_id} is in the ledger.", field="upload_id"
            )
        moved = state != _MOVES_TO[event]
        if moved:
            con.execute(
                'INSERT INTO engine.upload_events (seq, upload_id, event, "at") '
                "SELECT coalesce(max(seq), 0) + 1, $id, $event, "
                'greatest($at, coalesce(max("at"), $at)) FROM engine.upload_events',
                {"id": upload_id, "event": event, "at": at},
            )
        con.commit()
    except BaseException:
        con.rollback()
        raise
    return moved


def last_event_seq(con: duckdb.DuckDBPyConnection, *, on: date | None = None) -> int:
    row = con.execute(
        'SELECT coalesce(max(seq), 0) FROM engine.upload_events WHERE $on IS NULL OR "at" <= $on',
        {"on": on},
    ).fetchone()
    return int(row[0]) if row else 0


@dataclass(frozen=True)
class LoggedUpload:
    upload_id: str
    file: str
    platform: str
    breakdown: Breakdown
    known_at: date
    rows: int
    state: UploadState


_LOGGED_UPLOADS = (
    "SELECT u.upload_id, u.source_file, u.platform, u.breakdown, u.known_at, u.rows, "
    "CASE WHEN r.upload_id IS NULL THEN 'live' ELSE 'retracted' END "
    "FROM engine.uploads u "
    "LEFT JOIN engine.retracted_on(coalesce(?::DATE, DATE 'infinity')) r "
    "ON r.upload_id = u.upload_id "
)


def _state(text: str) -> UploadState:
    return "retracted" if text == "retracted" else "live"


def _logged(rows: list[Any]) -> list[LoggedUpload]:
    return [
        LoggedUpload(str(u), str(f), str(p), Breakdown.parse(str(b)), k, int(n), _state(str(s)))
        for u, f, p, b, k, n, s in rows
    ]


def upload_rows(
    con: duckdb.DuckDBPyConnection, *, known_by: date | None = None
) -> list[LoggedUpload]:
    rows = con.execute(
        _LOGGED_UPLOADS + "WHERE ? IS NULL OR u.known_at <= ? ORDER BY u.known_at, u.upload_id",
        [known_by, known_by, known_by],
    ).fetchall()
    return _logged(rows)


def uploads_named(
    con: duckdb.DuckDBPyConnection, upload_ids: tuple[str, ...]
) -> dict[str, LoggedUpload]:
    rows = con.execute(
        _LOGGED_UPLOADS + "WHERE list_contains(?::VARCHAR[], u.upload_id)",
        [None, list(upload_ids)],
    ).fetchall()
    return {u.upload_id: u for u in _logged(rows)}


def decisions(
    con: duckdb.DuckDBPyConnection,
) -> dict[str, Literal["approved", "rejected"]]:
    rows = con.execute(
        "SELECT recommendation_id, verdict FROM engine.decisions "
        "ORDER BY decided_at DESC, recommendation_id"
    ).fetchall()
    return {str(rid): _parse_verdict(str(rid), str(verdict)) for rid, verdict in rows}


def _parse_verdict(recommendation_id: str, verdict: str) -> Literal["approved", "rejected"]:
    match verdict:
        case "approved":
            return "approved"
        case "rejected":
            return "rejected"
    raise ValueError(
        f"engine.decisions has verdict {verdict!r} for {recommendation_id}; "
        "expected 'approved' or 'rejected'"
    )


def upload_quality(con: duckdb.DuckDBPyConnection, upload_ids: tuple[str, ...]) -> QualityReport:
    if not upload_ids:
        return QualityReport()
    rows = con.execute(
        "SELECT quality FROM engine.uploads WHERE list_contains(?, upload_id) ORDER BY upload_id",
        [list(upload_ids)],
    ).fetchall()
    issues = tuple(i for (q,) in rows for i in QualityReport.from_json(q).issues)
    return QualityReport(issues)


def _entity_col(level: EntityLevel) -> str:
    return {"campaign": "campaign_key", "ad": "ad_key"}[level]


def _name_col(level: EntityLevel) -> str:
    return {"campaign": "campaign_name", "ad": "ad_name"}[level]


def _cut_cte(as_of: date, level: EntityLevel) -> str:
    ent = _entity_col(level)
    return f"""
    cut AS (
        SELECT platform, account_key, {ent} AS entity_key,
               first(breakdown ORDER BY
                     CASE WHEN breakdown = '' THEN 0
                          ELSE length(breakdown) - length(replace(breakdown, '+', '')) + 1 END,
                     breakdown) AS cut
        FROM engine.observations(DATE '{as_of.isoformat()}')
        GROUP BY ALL
    )"""


def _names_cte(as_of: date, level: EntityLevel) -> str:
    ent, name = _entity_col(level), _name_col(level)
    return f"""
    names AS (
        SELECT platform, account_key, {ent} AS entity_key, {name} AS entity_name
        FROM engine.observations(DATE '{as_of.isoformat()}')
        WHERE coalesce({name}, '') <> ''
        QUALIFY row_number() OVER (
            PARTITION BY platform, account_key, {ent}
            ORDER BY known_at DESC, _loaded_at DESC, {name}) = 1
    )"""


def _sum_measures(prefix: str = "") -> str:
    return ", ".join(f"sum({prefix}{m}) AS {m}" for m in MEASURES)


@dataclass(frozen=True)
class Snapshot:
    as_of: date
    snapshot_id: str
    _con: duckdb.DuckDBPyConnection
    _history: dict[tuple[EntityLevel, int], pd.DataFrame] = field(
        default_factory=dict, compare=False, repr=False
    )
    _findings: dict[tuple[Analysis, Scope], list[Finding]] = field(
        default_factory=dict, compare=False, repr=False
    )

    def findings(self, analysis: Analysis, scope: Scope) -> list[Finding]:
        key = (analysis, scope)
        if key not in self._findings:
            self._findings[key] = analysis.run(self, scope)
        return list(self._findings[key])

    def _d(self) -> str:
        return f"DATE '{self.as_of.isoformat()}'"

    @staticmethod
    def _window(date_from: date | None, date_to: date | None, col: str = "date") -> str:
        out = ""
        if date_from:
            out += f" AND {col} >= DATE '{date_from.isoformat()}'"
        if date_to:
            out += f" AND {col} <= DATE '{date_to.isoformat()}'"
        return out

    def breakdowns(self) -> list[Breakdown]:
        rows = self._con.execute(
            f"SELECT DISTINCT breakdown FROM engine.observations({self._d()}) ORDER BY 1"
        ).fetchall()
        return [Breakdown.parse(b) for (b,) in rows]

    def cut_stats(self) -> pd.DataFrame:
        present = ", ".join(f"count({m}) AS n_{m}" for m in MEASURES)
        return self._con.execute(
            f"""
            WITH c AS (SELECT * FROM engine.delivery_as_of({self._d()}))
            SELECT breakdown, max(ad_key <> '') AS has_ads,
                   count(DISTINCT campaign_key) AS campaigns, count(DISTINCT ad_key) AS ads,
                   count(DISTINCT segment) AS segments, count(DISTINCT date) AS days,
                   min(date) AS date_min, max(date) AS date_max,
                   coalesce(sum(clicks), 0) AS clicks, coalesce(sum(conversions), 0) AS conversions,
                   coalesce(median(conversions), 0) AS median_events,
                   list(DISTINCT currency) FILTER (WHERE currency IS NOT NULL) AS currencies,
                   {present}
            FROM c GROUP BY breakdown ORDER BY breakdown
            """
        ).df()

    def cells(
        self,
        breakdown: Breakdown,
        level: EntityLevel,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> pd.DataFrame:
        ent = _entity_col(level)
        return self._con.execute(
            f"""
            WITH {_names_cte(self.as_of, level)}
            SELECT d.date, d.platform, d.account_key, d.{ent} AS entity_key,
                   coalesce(max(n.entity_name), '') AS entity_name,
                   d.segment, list(DISTINCT d.upload_id ORDER BY d.upload_id) AS upload_ids,
                   {_sum_measures("d.")}
            FROM engine.delivery_as_of({self._d()}) d
            LEFT JOIN names n ON n.platform = d.platform AND n.account_key = d.account_key
                             AND n.entity_key = d.{ent}
            WHERE d.breakdown = ? {self._window(date_from, date_to, "d.date")}
            GROUP BY d.date, d.platform, d.account_key, d.{ent}, d.segment
            ORDER BY ALL
            """,
            [breakdown.key],
        ).df()

    def totals(
        self,
        level: EntityLevel,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> pd.DataFrame:
        ent = _entity_col(level)
        return self._con.execute(
            f"""
            WITH {_cut_cte(self.as_of, level)},
            {_names_cte(self.as_of, level)}
            SELECT d.date, d.platform, d.account_key, d.{ent} AS entity_key,
                   coalesce(max(n.entity_name), '') AS entity_name,
                   list(DISTINCT d.upload_id ORDER BY d.upload_id) AS upload_ids,
                   {_sum_measures("d.")}
            FROM engine.delivery_as_of({self._d()}) d
            JOIN cut ON cut.platform = d.platform AND cut.account_key = d.account_key
                    AND cut.entity_key = d.{ent} AND cut.cut = d.breakdown
            LEFT JOIN names n ON n.platform = d.platform AND n.account_key = d.account_key
                             AND n.entity_key = d.{ent}
            WHERE TRUE {self._window(date_from, date_to, "d.date")}
            GROUP BY d.date, d.platform, d.account_key, d.{ent}
            ORDER BY ALL
            """
        ).df()

    def restatements(self, level: EntityLevel, *, max_age_days: int) -> pd.DataFrame:
        key = (level, max_age_days)
        if key not in self._history:
            wider = [
                frame
                for (kept_level, kept_age), frame in self._history.items()
                if kept_level == level and kept_age > max_age_days
            ]
            self._history[key] = (
                wider[0][wider[0]["age_days"] <= max_age_days].reset_index(drop=True)
                if wider
                else self._read_restatements(level, max_age_days)
            )
        return self._history[key].copy()

    def _read_restatements(self, level: EntityLevel, max_age_days: int) -> pd.DataFrame:
        ent = _entity_col(level)
        cell = "platform, account_key, campaign_key, ad_key, segment, date"
        return self._con.execute(
            f"""
            WITH {_cut_cte(self.as_of, level)},
            obs AS (
                SELECT o.*, o.{ent} AS entity_key FROM engine.observations({self._d()}) o
                JOIN cut ON cut.platform = o.platform AND cut.account_key = o.account_key
                        AND cut.entity_key = o.{ent} AND cut.cut = o.breakdown
                WHERE o.known_at - o.date <= {int(max_age_days)}
                QUALIFY row_number() OVER (
                    PARTITION BY {", ".join("o." + c.strip() for c in cell.split(","))},
                                 o.known_at ORDER BY o._loaded_at DESC) = 1
            ),
            times AS (SELECT DISTINCT platform, account_key, entity_key, date, known_at FROM obs),
            grid AS (
                SELECT c.*, t.known_at AS version_at
                FROM (SELECT DISTINCT {cell}, entity_key FROM obs) c
                JOIN times t USING (platform, account_key, entity_key, date)
            ),
            v AS (
                SELECT g.platform, g.account_key, g.entity_key, g.date, g.version_at,
                       {", ".join(f"o.{m}" for m in MEASURES)}
                FROM grid g ASOF JOIN obs o
                  ON g.platform = o.platform AND g.account_key = o.account_key
                 AND g.campaign_key = o.campaign_key AND g.ad_key = o.ad_key
                 AND g.segment = o.segment AND g.date = o.date
                 AND g.version_at >= o.known_at
            )
            SELECT date, platform, account_key, entity_key, version_at AS known_at,
                   CAST(version_at - date AS INTEGER) AS age_days, {_sum_measures()}
            FROM v GROUP BY ALL ORDER BY ALL
            """
        ).df()


def latest_upload_day(con: duckdb.DuckDBPyConnection) -> date:
    held = con.execute(
        'SELECT count(*), (SELECT max("at") FROM engine.upload_events) '
        "FROM engine.retracted_on(DATE 'infinity')"
    ).fetchone()
    if not held or not held[0]:
        row = con.execute("SELECT max(known_at) FROM engine.delivery_rows").fetchone()
        if not row or row[0] is None:
            raise EmptyLedger(NO_UPLOADS_TEXT)
        newest: date = row[0]
        return newest
    moved: date = held[1]
    row = con.execute("SELECT max(known_at) FROM engine.observations(DATE 'infinity')").fetchone()
    if not row or row[0] is None:
        raise AllRetracted(ALL_RETRACTED_TEXT, moved)
    live: date = row[0]
    return max(live, moved)


def ledger_mark(con: duckdb.DuckDBPyConnection) -> tuple[int, int]:
    row = con.execute(
        "SELECT (SELECT count(*) FROM raw.upload_delivery), "
        "(SELECT coalesce(max(seq), 0) FROM engine.upload_events)"
    ).fetchone()
    return (int(row[0]), int(row[1])) if row else (0, 0)


def snapshot(con: duckdb.DuckDBPyConnection, as_of: date | None = None) -> Snapshot:
    if as_of is None:
        as_of = latest_upload_day(con)
    ids = con.execute(
        "SELECT DISTINCT upload_id FROM engine.observations(?) ORDER BY 1",
        [as_of],
    ).fetchall()
    digest = hashlib.sha256("\n".join(str(i) for (i,) in ids).encode()).hexdigest()[:16]
    return Snapshot(as_of, digest, con)


def _inputs_by_day(con: duckdb.DuckDBPyConnection, as_of: date) -> pd.DataFrame:
    import pandas as pd

    pairs = con.execute(
        "SELECT DISTINCT known_at, upload_id FROM engine.observations(?) ORDER BY ALL",
        [as_of],
    ).fetchall()
    chain = hashlib.sha256()
    out = []
    for known_at, group in groupby(pairs, key=itemgetter(0)):
        for _, upload_id in group:
            chain.update(f"{known_at}|{upload_id}\n".encode())
        out.append((known_at, chain.hexdigest()[:16]))
    return pd.DataFrame(out, columns=["known_at", "digest"])


_LEVELS: tuple[EntityLevel, ...] = ("campaign", "ad")


def _memo_cte(as_of: date, level: EntityLevel) -> str:
    return f"""
            {_cut_cte(as_of, level)},
            inputs AS (SELECT CAST(known_at AS DATE) AS known_at, digest FROM score_inputs),
            memo AS (
                SELECT m.* FROM engine.score_memo m
                JOIN inputs i ON i.known_at = m.resolved_on AND i.digest = m.inputs
                JOIN engine.estimates e USING (estimate_id)
                JOIN cut ON cut.platform = e.platform AND cut.account_key = e.account_key
                        AND cut.entity_key = e.entity_key AND cut.cut = m.cut
                WHERE e.level = '{level}'
            )"""


def _fill_memo(con: duckdb.DuckDBPyConnection, as_of: date, made: str, level: EntityLevel) -> None:
    ent = _entity_col(level)
    num = " ".join(f"WHEN '{m.name}' THEN {m.numerator}" for m in Metric)
    den = " ".join(f"WHEN '{m.name}' THEN {m.denominator}" for m in Metric if m.denominator)
    counts = ", ".join(f"'{m.name}'" for m in Metric if not m.denominator)
    order = "campaign_key, ad_key, breakdown, segment, date"
    d = f"DATE '{as_of.isoformat()}'"
    con.execute(
        f"""
        INSERT INTO engine.score_memo
        WITH {_memo_cte(as_of, level)},
        p AS (
            SELECT e.*, unnest(generate_series(e.t_date_from, e.t_date_to,
                                               INTERVAL 1 DAY))::DATE AS tdate
            FROM engine.estimates e
            WHERE e.t_resolves_on IS NOT NULL AND e.t_resolves_on <= {d}
              AND e.as_of {made} {d} AND e.level = '{level}'
              AND e.estimate_id NOT IN (SELECT estimate_id FROM memo)
        ),
        o AS (
            SELECT o.*, o.{ent} AS entity_key, cut.cut
            FROM engine.observations({d}) o
            JOIN cut ON cut.platform = o.platform AND cut.account_key = o.account_key
                    AND cut.entity_key = o.{ent}
        ),
        pc AS (
            SELECT p.estimate_id, p.metric, p.t_resolves_on, o.*
            FROM p JOIN o
              ON o.platform = p.platform AND o.account_key = p.account_key
             AND o.entity_key = p.entity_key AND o.date = p.tdate
             AND ((p.breakdown = '' AND o.breakdown = o.cut)
                  OR (p.breakdown <> '' AND o.breakdown = p.breakdown
                      AND o.segment = p.segment))
        ),
        resolved AS (
            SELECT estimate_id, min(known_at) AS resolved_on FROM pc
            WHERE known_at >= t_resolves_on GROUP BY 1
        ),
        latest AS (
            SELECT pc.* , r.resolved_on FROM pc JOIN resolved r USING (estimate_id)
            WHERE pc.known_at <= r.resolved_on
            QUALIFY row_number() OVER (
                PARTITION BY estimate_id, campaign_key, ad_key, breakdown, segment, date
                ORDER BY known_at DESC, _loaded_at DESC) = 1
        ),
        actual AS (
            SELECT estimate_id, any_value(resolved_on) AS resolved_on,
                   any_value(cut) AS cut,
                   CASE WHEN any_value(metric) IN ({counts})
                        THEN sum(CASE metric {num} END ORDER BY {order})
                        ELSE sum(CASE metric {num} END ORDER BY {order})
                             / nullif(sum(CASE metric {den} END ORDER BY {order}), 0)
                   END AS actual
            FROM latest
            GROUP BY estimate_id
        )
        SELECT a.estimate_id, i.digest, a.cut, a.resolved_on, a.actual
        FROM actual a JOIN inputs i ON i.known_at = a.resolved_on
        """
    )


@contextmanager
def _memoised(con: duckdb.DuckDBPyConnection, as_of: date, strictly_before: bool) -> Iterator[str]:
    made = "<" if strictly_before else "<="
    con.register("score_inputs", _inputs_by_day(con, as_of))
    try:
        for level in _LEVELS:
            _fill_memo(con, as_of, made, level)
        yield made
    finally:
        con.unregister("score_inputs")


def scores(
    con: duckdb.DuckDBPyConnection, *, as_of: date, strictly_before: bool = False
) -> list[Score]:
    out: list[Score] = []
    d = f"DATE '{as_of.isoformat()}'"
    with _memoised(con, as_of, strictly_before) as made:
        for level in _LEVELS:
            rows = con.execute(
                f"""
                WITH {_memo_cte(as_of, level)}
                SELECT e.estimate_id, e.analysis, e.stratum, e.as_of, m.resolved_on, m.actual,
                       e.raw_point, e.raw_lo, e.raw_hi, e.point, e.lo, e.hi, e.interval_level,
                       map_keys(e.baselines), map_values(e.baselines), e.metric, e.events
                FROM memo m JOIN engine.estimates e USING (estimate_id)
                WHERE m.actual IS NOT NULL AND e.as_of {made} {d}
                ORDER BY e.as_of, e.estimate_id
                """
            ).fetchall()
            for r in rows:
                out.append(
                    Score(
                        estimate_id=r[0],
                        analysis=AnalysisKey.parse(r[1]),
                        stratum=r[2],
                        as_of=r[3],
                        resolved_on=r[4],
                        actual=float(r[5]),
                        raw=Interval(r[6], r[7], r[8], r[12]),
                        corrected=Interval(r[9], r[10], r[11], r[12]),
                        baselines=dict(zip(r[13], r[14], strict=True)),
                        metric=Metric[r[15]],
                        events=r[16],
                    )
                )
    return out


def score_table(
    con: duckdb.DuckDBPyConnection, *, as_of: date, strictly_before: bool = False
) -> ScoreTable:
    d = f"DATE '{as_of.isoformat()}'"
    edges = "".join(f" + CAST(e.events >= {edge} AS INTEGER)" for edge in SIZE_EDGES)
    bands = "[" + ", ".join(f"'{band}'" for band in SIZE_BANDS) + "]"
    names = [
        n
        for (n,) in con.execute(
            "SELECT DISTINCT unnest(map_keys(baselines)) AS n FROM engine.estimates "
            "WHERE baselines IS NOT NULL ORDER BY n"
        ).fetchall()
    ]
    picks = "".join(
        f", list_extract(map_extract(e.baselines, '{n}'), 1) AS b{i}" for i, n in enumerate(names)
    )
    parts: list[dict[str, np.ndarray]] = []
    with _memoised(con, as_of, strictly_before) as made:
        for level in _LEVELS:
            parts.append(
                con.execute(
                    f"""
                    WITH {_memo_cte(as_of, level)}
                    SELECT e.analysis AS analysis, e.stratum AS stratum,
                           CASE WHEN e.events IS NULL THEN '{UNKNOWN_SIZE}'
                                ELSE list_extract({bands}, 1{edges}) END AS size,
                           e.metric AS metric, coalesce(e.events, 0.0) AS events,
                           e.events IS NOT NULL AS has_events,
                           m.actual AS actual, e.interval_level AS level,
                           e.raw_point AS raw_point, e.raw_lo AS raw_lo, e.raw_hi AS raw_hi,
                           e.point AS point, e.lo AS lo, e.hi AS hi{picks}
                    FROM memo m JOIN engine.estimates e USING (estimate_id)
                    WHERE m.actual IS NOT NULL AND e.as_of {made} {d}
                    ORDER BY e.as_of, e.estimate_id
                    """
                ).fetchnumpy()
            )
    cols = {k: np.ma.getdata(np.ma.concatenate([p[k] for p in parts])) for k in parts[0]}
    return ScoreTable(
        analysis=cols["analysis"],
        stratum=cols["stratum"],
        size=cols["size"],
        metric=cols["metric"],
        events=cols["events"],
        has_events=cols["has_events"],
        actual=cols["actual"],
        level=cols["level"],
        raw_point=cols["raw_point"],
        raw_lo=cols["raw_lo"],
        raw_hi=cols["raw_hi"],
        point=cols["point"],
        lo=cols["lo"],
        hi=cols["hi"],
        baselines={
            n: np.ma.filled(np.ma.concatenate([p[f"b{i}"] for p in parts]), np.nan)
            for i, n in enumerate(names)
        },
    )


def _to_row(e: Estimate) -> dict[str, object]:
    f, s = e.finding, e.finding.subject
    c = f.commitment
    ev = f.evidence
    evidence = {
        "rows": ev.rows,
        "events": ev.events,
        "date_from": ev.date_from.isoformat(),
        "date_to": ev.date_to.isoformat(),
        "upload_ids": list(ev.upload_ids),
        "steps": [{"code": st.code, "values": st.values} for st in ev.steps],
    }
    return {
        "estimate_id": e.estimate_id,
        "estimate_key": e.estimate_key,
        "analysis": str(e.analysis),
        "as_of": e.as_of,
        "snapshot_id": e.snapshot_id,
        "platform": s.entity.platform,
        "account_key": s.entity.account_key,
        "level": s.entity.level,
        "entity_key": s.entity.key,
        "entity_name": s.entity.name,
        "breakdown": s.segment.breakdown.key,
        "segment": s.segment.key,
        "metric": f.metric.name,
        "rank": f.rank,
        "raw_point": f.value.point,
        "raw_lo": f.value.lo,
        "raw_hi": f.value.hi,
        "point": e.value.point,
        "lo": e.value.lo,
        "hi": e.value.hi,
        "interval_level": e.value.level,
        "cal_bias": e.calibration.bias,
        "cal_widen": e.calibration.widen,
        "cal_n_scored": e.calibration.n_scored,
        "cal_coverage_before": e.calibration.coverage_before,
        "flags": sorted(fl.value for fl in f.flags),
        "evidence": json.dumps(evidence),
        "t_date_from": c.target.date_from if c else None,
        "t_date_to": c.target.date_to if c else None,
        "t_resolves_on": c.target.resolves_on if c else None,
        "baseline_keys": list(c.baselines) if c else None,
        "baseline_values": [float(v) for v in c.baselines.values()] if c else None,
        "stratum": c.stratum if c else None,
        "events": c.events if c else None,
    }


_SELECT = (
    "SELECT estimate_id, analysis, as_of, snapshot_id, platform, account_key, level, "
    "entity_key, entity_name, breakdown, segment, metric, rank, raw_point, raw_lo, raw_hi, "
    "point, lo, hi, interval_level, cal_bias, cal_widen, cal_n_scored, cal_coverage_before, "
    "flags, evidence, t_date_from, t_date_to, t_resolves_on, map_keys(baselines), "
    "map_values(baselines), stratum, events FROM engine.estimates"
)


def _from_row(r: tuple) -> Estimate:
    (
        eid,
        analysis,
        as_of,
        snap,
        platform,
        account,
        level,
        ent,
        name,
        bd,
        seg,
        metric,
        rank,
        rp,
        rlo,
        rhi,
        p,
        lo,
        hi,
        lvl,
        bias,
        widen,
        n,
        cov,
        flags,
        evidence,
        tf,
        tt,
        tr,
        bk,
        bv,
        stratum,
        events,
    ) = r
    ev = json.loads(evidence)
    breakdown = Breakdown.parse(bd)
    commitment = (
        Commitment(Target(tf, tt, tr), dict(zip(bk, bv, strict=True)), stratum, events)
        if tr
        else None
    )
    finding = Finding(
        subject=Subject(
            Entity(platform, account, level, ent, name or ""), Segment.parse(breakdown, seg)
        ),
        metric=Metric[metric],
        value=Interval(rp, rlo, rhi, lvl),
        evidence=Evidence(
            rows=ev["rows"],
            events=ev["events"],
            date_from=date.fromisoformat(ev["date_from"]),
            date_to=date.fromisoformat(ev["date_to"]),
            upload_ids=tuple(ev["upload_ids"]),
            steps=tuple(Step(s["code"], s["values"]) for s in ev["steps"]),
        ),
        flags=frozenset(Flag(f) for f in flags),
        commitment=commitment,
        rank=rank,
    )
    est = Estimate(
        AnalysisKey.parse(analysis),
        as_of,
        snap,
        finding,
        Interval(p, lo, hi, lvl),
        CalibrationUsed(bias, widen, n, cov),
    )
    if est.estimate_id != eid:
        raise RuntimeError(f"estimate {eid} does not hash to its own id")
    return est


def get_estimate(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Estimate:
    rows = con.execute(
        f"{_SELECT} WHERE starts_with(estimate_id, ?) LIMIT 2", [estimate_id]
    ).fetchall()
    if len(rows) != 1:
        found = "no" if not rows else "more than one"
        raise ValueError(f"{found} estimate matches {estimate_id!r}")
    return _from_row(rows[0])


_RANKED = (
    "(rank IN (1, 2) OR EXISTS (SELECT 1 FROM engine.estimates r WHERE r.as_of = estimates.as_of "
    "AND r.rank IN (1, 2) AND r.analysis = estimates.analysis "
    "AND r.platform = estimates.platform AND r.account_key = estimates.account_key "
    "AND r.level = estimates.level AND r.entity_key = estimates.entity_key "
    "AND r.breakdown = estimates.breakdown AND r.segment = estimates.segment "
    "AND r.metric = estimates.metric))"
)


def current_estimates(
    con: duckdb.DuckDBPyConnection,
    as_of: date,
    entity_keys: list[str] | None = None,
    *,
    ranked_only: bool = False,
) -> list[Estimate]:
    where = ["as_of = ?"]
    params: list[object] = [as_of]
    if entity_keys is not None:
        where.append("list_contains(?, entity_key)")
        params.append(entity_keys)
    if ranked_only:
        where.append(_RANKED)
    rows = con.execute(
        f"{_SELECT} WHERE {' AND '.join(where)} ORDER BY estimate_key", params
    ).fetchall()
    return [_from_row(r) for r in rows]


def campaign_accounts(con: duckdb.DuckDBPyConnection, key: str) -> list[tuple[str, str]]:
    rows = con.execute(
        "SELECT DISTINCT platform, account_key FROM engine.estimates "
        "WHERE level = 'campaign' AND entity_key = ? ORDER BY ALL",
        [key],
    ).fetchall()
    return [(platform, account) for platform, account in rows]


def latest_estimates_day(con: duckdb.DuckDBPyConnection) -> date | None:
    moved = con.execute("SELECT count(*) FROM engine.upload_events").fetchone()
    if not moved or not moved[0]:
        row = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()
        return row[0] if row else None
    try:
        default = latest_upload_day(con)
    except AllRetracted as every:
        default = every.since
    capped = con.execute(
        "SELECT max(as_of) FROM engine.estimates WHERE as_of <= ?", [default]
    ).fetchone()
    return capped[0] if capped else None
