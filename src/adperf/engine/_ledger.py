"""The ledger: the only module that reads or writes the warehouse for the engine.

Two append-only facts and one user-authored fact:

  raw.upload_delivery   "upload U, known on day K, said cell X had these counts"
  engine.estimates      "on day D, given snapshot S, analysis A answered Q with V"
  engine.decisions      "the person approved / rejected recommendation R"

Everything else (current delivery, outcomes, scores, calibration) is derived from those by
a query parameterised on `as_of`.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import dataclass
from datetime import date
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import pandas as pd

from adperf.warehouse import load_parquet

from ._types import (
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

# --------------------------------------------------------------------------- schema

#: The one definition of a delivery row: (column, type, role).
DELIVERY_SCHEMA: tuple[tuple[str, str, str], ...] = (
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

-- Rows loaded before the engine have NULL breakdown / segment / known_at and read as the
-- total cut known on their load date.
CREATE OR REPLACE VIEW engine.observations AS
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

CREATE OR REPLACE MACRO engine.delivery_as_of(d) AS TABLE
SELECT * FROM engine.observations
WHERE known_at <= d
QUALIFY row_number() OVER (
    PARTITION BY platform, account_key, campaign_key, ad_key, breakdown, segment, date
    ORDER BY known_at DESC, _loaded_at DESC) = 1;

CREATE TABLE IF NOT EXISTS engine.estimates (
    estimate_id   VARCHAR PRIMARY KEY,
    estimate_key  VARCHAR NOT NULL UNIQUE,  -- first write wins per question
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
    events        DOUBLE,  -- Commitment.events; NULL on rows logged before it existed
    logged_at    TIMESTAMP NOT NULL DEFAULT current_timestamp,
    CHECK ((t_resolves_on IS NULL) = (baselines IS NULL)),
    CHECK ((t_resolves_on IS NULL) = (stratum IS NULL)),
    CHECK (baselines IS NULL OR map_contains(baselines, 'naive')),
    CHECK (t_resolves_on IS NULL OR t_resolves_on > as_of)
);

-- A memo, not a fact: deleting it changes no answer. An outcome resolved on day R reads
-- only uploads known on or before R, so it is keyed by a digest of those uploads and by the
-- cut it was read from. A backdated upload or a new cut changes the key, and the old row
-- is simply never matched again.
CREATE TABLE IF NOT EXISTS engine.score_memo (
    estimate_id  VARCHAR NOT NULL,
    inputs       VARCHAR NOT NULL,
    cut          VARCHAR NOT NULL,
    resolved_on  DATE    NOT NULL,
    actual       DOUBLE,
    PRIMARY KEY (estimate_id, inputs, cut)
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


def ensure_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Idempotent. Creates or extends raw.upload_delivery, then the engine objects."""
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(_RAW_DDL)
    types = {c: t for c, t, _ in DELIVERY_SCHEMA}
    for col in (*_NEW_COLUMNS, "_source_file"):
        col_type = types.get(col, "VARCHAR")
        con.execute(f"ALTER TABLE raw.upload_delivery ADD COLUMN IF NOT EXISTS {col} {col_type}")
    con.execute(_DDL)
    con.execute("ALTER TABLE engine.estimates ADD COLUMN IF NOT EXISTS events DOUBLE")


# --------------------------------------------------------------------------- writes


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
    """Append one upload's rows and its `engine.uploads` record. Returns rows written.

    Idempotent: `load_parquet` skips a Parquet it has seen, and the uploads row is written
    after the load, so a crash between the two is repaired by running again.
    """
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
    """Insert estimates whose question was not yet answered. First write wins per
    estimate_key. Returns (rows added, questions whose stored answer differs: drift)."""
    if not estimates:
        return 0, 0
    df = pd.DataFrame([_to_row(e) for e in estimates])
    before = _count(con)
    drift_row = con.execute(
        "SELECT count(*) FROM df JOIN engine.estimates e USING (estimate_key) "
        "WHERE e.estimate_id <> df.estimate_id"
    ).fetchone()
    cols = [c for c in df.columns if c not in ("baseline_keys", "baseline_values")]
    # An anti-join, not INSERT OR IGNORE: same rows kept, but DuckDB's conflict path checks
    # row by row and took ~12 s per 10k estimates on a 150k-row ledger.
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
        "(recommendation_id, verdict, action, basis, note) VALUES (?, ?, ?, ?, ?)",
        [recommendation_id, verdict, action, list(basis), note],
    )


def decisions(
    con: duckdb.DuckDBPyConnection,
) -> dict[str, Literal["approved", "rejected"]]:
    # The table's CHECK constraint holds verdict to these two values.
    return dict(con.execute("SELECT recommendation_id, verdict FROM engine.decisions").fetchall())


def upload_quality(con: duckdb.DuckDBPyConnection, upload_ids: tuple[str, ...]) -> QualityReport:
    if not upload_ids:
        return QualityReport()
    rows = con.execute(
        "SELECT quality FROM engine.uploads WHERE list_contains(?, upload_id) ORDER BY upload_id",
        [list(upload_ids)],
    ).fetchall()
    issues = tuple(i for (q,) in rows for i in QualityReport.from_json(q).issues)
    return QualityReport(issues)


# --------------------------------------------------------------------------- reads


def _entity_col(level: EntityLevel) -> str:
    return {"campaign": "campaign_key", "ad": "ad_key"}[level]


def _name_col(level: EntityLevel) -> str:
    return {"campaign": "campaign_name", "ad": "ad_name"}[level]


def _cut_cte(as_of: date, level: EntityLevel) -> str:
    """The one cut per series (amendment 3): the total cut if any upload of the entity
    known at `as_of` has it, else the coarsest breakdown. Every version uses that cut, so
    a change of cut between uploads cannot look like late conversions."""
    ent = _entity_col(level)
    return f"""
    cut AS (
        SELECT platform, account_key, {ent} AS entity_key,
               first(breakdown ORDER BY
                     CASE WHEN breakdown = '' THEN 0
                          ELSE length(breakdown) - length(replace(breakdown, '+', '')) + 1 END,
                     breakdown) AS cut
        FROM engine.observations
        WHERE known_at <= DATE '{as_of.isoformat()}'
        GROUP BY ALL
    )"""


def _sum_measures(prefix: str = "") -> str:
    return ", ".join(f"sum({prefix}{m}) AS {m}" for m in MEASURES)


@dataclass(frozen=True)
class Snapshot:
    """Everything the engine knew on `as_of`. The only way analyses see delivery data."""

    as_of: date
    snapshot_id: str
    _con: duckdb.DuckDBPyConnection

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
            f"SELECT DISTINCT breakdown FROM engine.observations WHERE known_at <= {self._d()} "
            "ORDER BY 1"
        ).fetchall()
        return [Breakdown.parse(b) for (b,) in rows]

    def cut_stats(self) -> pd.DataFrame:
        """One row per breakdown: what the cut contains, for the data profile."""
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
        """Current value of each cell of one breakdown, rolled up to `level`."""
        ent, name = _entity_col(level), _name_col(level)
        return self._con.execute(
            f"""
            SELECT date, platform, account_key, {ent} AS entity_key, max({name}) AS entity_name,
                   segment, list(DISTINCT upload_id ORDER BY upload_id) AS upload_ids,
                   {_sum_measures()}
            FROM engine.delivery_as_of({self._d()})
            WHERE breakdown = ? {self._window(date_from, date_to)}
            GROUP BY date, platform, account_key, {ent}, segment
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
        """Delivery per (date, entity) from the one cut chosen per series."""
        ent, name = _entity_col(level), _name_col(level)
        return self._con.execute(
            f"""
            WITH {_cut_cte(self.as_of, level)}
            SELECT d.date, d.platform, d.account_key, d.{ent} AS entity_key,
                   max(d.{name}) AS entity_name,
                   list(DISTINCT d.upload_id ORDER BY d.upload_id) AS upload_ids,
                   {_sum_measures("d.")}
            FROM engine.delivery_as_of({self._d()}) d
            JOIN cut ON cut.platform = d.platform AND cut.account_key = d.account_key
                    AND cut.entity_key = d.{ent} AND cut.cut = d.breakdown
            WHERE TRUE {self._window(date_from, date_to, "d.date")}
            GROUP BY d.date, d.platform, d.account_key, d.{ent}
            ORDER BY ALL
            """
        ).df()

    def restatements(self, level: EntityLevel, *, max_age_days: int) -> pd.DataFrame:
        """How each (date, entity) total grew as it was re-uploaded: one row per version.

        Columns: date, platform, account_key, entity_key, known_at, age_days, measures.
        Each version is the sum of the cut's cells at their latest value known that day.
        """
        ent = _entity_col(level)
        cell = "platform, account_key, campaign_key, ad_key, segment, date"
        return self._con.execute(
            f"""
            WITH {_cut_cte(self.as_of, level)},
            obs AS (
                SELECT o.*, o.{ent} AS entity_key FROM engine.observations o
                JOIN cut ON cut.platform = o.platform AND cut.account_key = o.account_key
                        AND cut.entity_key = o.{ent} AND cut.cut = o.breakdown
                WHERE o.known_at <= {self._d()}
                  AND o.known_at - o.date <= {int(max_age_days)}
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


def snapshot(con: duckdb.DuckDBPyConnection, as_of: date | None = None) -> Snapshot:
    """`as_of=None` means the latest known_at in the ledger, not the wall clock."""
    if as_of is None:
        row = con.execute("SELECT max(known_at) FROM engine.observations").fetchone()
        if not row or row[0] is None:
            raise ValueError("nothing has been uploaded yet; run `adperf ingest upload` first")
        as_of = row[0]
    ids = con.execute(
        "SELECT DISTINCT upload_id FROM engine.observations WHERE known_at <= ? ORDER BY 1",
        [as_of],
    ).fetchall()
    digest = hashlib.sha256("\n".join(str(i) for (i,) in ids).encode()).hexdigest()[:16]
    return Snapshot(as_of, digest, con)


def _inputs_by_day(con: duckdb.DuckDBPyConnection, as_of: date) -> pd.DataFrame:
    """For each known_at up to `as_of`: a digest of every upload known on or before it."""
    pairs = con.execute(
        "SELECT DISTINCT known_at, upload_id FROM engine.observations WHERE known_at <= ? "
        "ORDER BY ALL",
        [as_of],
    ).fetchall()
    chain = hashlib.sha256()
    out = []
    for known_at, group in groupby(pairs, key=itemgetter(0)):
        for _, upload_id in group:
            chain.update(f"{known_at}|{upload_id}\n".encode())
        out.append((known_at, chain.hexdigest()[:16]))
    return pd.DataFrame(out, columns=["known_at", "digest"])


def scores(
    con: duckdb.DuckDBPyConnection, *, as_of: date, strictly_before: bool = False
) -> list[Score]:
    """Every prediction whose outcome was observable on `as_of`, joined to that outcome.

    The outcome is read from the first upload on or after `resolves_on` that restated the
    target's cells, at each cell's latest version known on that day. strictly_before=True
    keeps only predictions made before `as_of`, which is what calibration uses.

    An outcome resolved on day R depends only on the uploads known on or before R and on
    the cut its cells were read from, so each one is computed once and kept in
    `engine.score_memo` under a digest of those uploads. Only predictions with no memo row
    for the current uploads and cut are computed here; the result equals a full recompute.
    """
    out: list[Score] = []
    made = "<" if strictly_before else "<="
    num = " ".join(f"WHEN '{m.name}' THEN {m.numerator}" for m in Metric)
    den = " ".join(f"WHEN '{m.name}' THEN {m.denominator}" for m in Metric if m.denominator)
    counts = ", ".join(f"'{m.name}'" for m in Metric if not m.denominator)
    d = f"DATE '{as_of.isoformat()}'"
    con.register("score_inputs", _inputs_by_day(con, as_of))
    levels: tuple[EntityLevel, ...] = ("campaign", "ad")
    for level in levels:
        ent = _entity_col(level)
        memo = f"""
            {_cut_cte(as_of, level)},
            inputs AS (SELECT CAST(known_at AS DATE) AS known_at, digest FROM score_inputs),
            memo AS (
                SELECT m.* FROM engine.score_memo m
                JOIN inputs i ON i.known_at = m.resolved_on AND i.digest = m.inputs
                JOIN engine.estimates e USING (estimate_id)
                JOIN cut ON cut.platform = e.platform AND cut.account_key = e.account_key
                        AND cut.entity_key = e.entity_key AND cut.cut = m.cut
                WHERE e.level = '{level}'  -- inputs stop at as_of, so resolved_on <= as_of
            )"""
        con.execute(
            f"""
            INSERT INTO engine.score_memo
            WITH {memo},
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
                FROM engine.observations o
                JOIN cut ON cut.platform = o.platform AND cut.account_key = o.account_key
                        AND cut.entity_key = o.{ent}
                WHERE o.known_at <= {d}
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
                       -- a count over several days or cells is their sum, a rate their ratio
                       CASE WHEN any_value(metric) IN ({counts}) THEN sum(CASE metric {num} END)
                            ELSE sum(CASE metric {num} END)
                                 / nullif(sum(CASE metric {den} END), 0) END AS actual
                FROM latest
                GROUP BY estimate_id
            )
            SELECT a.estimate_id, i.digest, a.cut, a.resolved_on, a.actual
            FROM actual a JOIN inputs i ON i.known_at = a.resolved_on
            """
        )
        rows = con.execute(
            f"""
            WITH {memo}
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
    con.unregister("score_inputs")
    return out


# --------------------------------------------------------------------------- estimate rows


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
    """Primary-key read; accepts a unique id prefix."""
    rows = con.execute(
        f"{_SELECT} WHERE starts_with(estimate_id, ?) LIMIT 2", [estimate_id]
    ).fetchall()
    if len(rows) != 1:
        found = "no" if not rows else "more than one"
        raise ValueError(f"{found} estimate matches {estimate_id!r}")
    return _from_row(rows[0])


def current_estimates(
    con: duckdb.DuckDBPyConnection, as_of: date, entity_keys: list[str] | None = None
) -> list[Estimate]:
    """The answer that stood for each question asked on `as_of` (first write wins), for
    every entity or only those named."""
    if entity_keys is not None:
        rows = con.execute(
            f"{_SELECT} WHERE as_of = ? AND list_contains(?, entity_key) ORDER BY estimate_key",
            [as_of, entity_keys],
        ).fetchall()
        return [_from_row(r) for r in rows]
    rows = con.execute(f"{_SELECT} WHERE as_of = ? ORDER BY estimate_key", [as_of]).fetchall()
    return [_from_row(r) for r in rows]
