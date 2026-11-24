"""Run the analyses as of one day, correct and log their answers, derive recommendations,
and the track record, decisions and replay built on them.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date
from itertools import groupby
from typing import TYPE_CHECKING, Literal

import pandas as pd

from . import _calibration, _capability, _ledger
from ._analyses import ANALYSES
from ._capability import Analysis, Capability
from ._ingest import ingest_rows
from ._ledger import ensure_schema
from ._totals import CampaignTotal
from ._types import (
    IDENTITY,
    Breakdown,
    Estimate,
    Finding,
    Flag,
    Issue,
    IssueCode,
    Metric,
    QualityReport,
    Recommendation,
    ScorecardRow,
    Severity,
    Verdict,
    _digest,
)
from ._words import _value

if TYPE_CHECKING:
    import duckdb


@dataclass(frozen=True)
class RunReport:
    as_of: date
    snapshot_id: str
    quality: QualityReport
    capabilities: tuple[Capability, ...]
    estimates: tuple[Estimate, ...]
    recommendations: tuple[Recommendation, ...]
    newly_logged: int  # 0 on a re-run with nothing new

    @property
    def totals(self) -> tuple[Estimate, ...]:
        """Each campaign's recent conversions and cost per conversion, largest first."""
        name = CampaignTotal().key.name
        mine = [e for e in self.estimates if e.analysis.name == name]
        size = {
            e.finding.subject.entity: e.value.point
            for e in mine
            if e.finding.metric is Metric.CONVERSIONS
        }
        return tuple(
            sorted(
                mine,
                key=lambda e: (
                    -size.get(e.finding.subject.entity, 0.0),
                    e.finding.subject.entity,
                    e.finding.metric is Metric.CPA,
                ),
            )
        )


def capabilities(con: duckdb.DuckDBPyConnection, *, as_of: date | None = None) -> list[Capability]:
    ensure_schema(con)
    snap = _ledger.snapshot(con, as_of)
    return _capability.detect(_capability.profile(snap), ANALYSES)


def run(
    con: duckdb.DuckDBPyConnection,
    *,
    as_of: date | None = None,
    analyses: tuple[Analysis, ...] = ANALYSES,
) -> RunReport:
    """Answer everything the data supports, as of one day.

    A function of (uploads known on or before as_of, estimates logged for earlier days).
    Running it twice adds nothing. `as_of=None` is the latest known_at in the ledger.
    """
    ensure_schema(con)
    snap = _ledger.snapshot(con, as_of)
    caps = _capability.detect(_capability.profile(snap), analyses)
    cal = _calibration.calibrate(_ledger.scores(con, as_of=snap.as_of, strictly_before=True))
    estimates = [
        _finalise(f, cap.analysis, snap, cal)
        for cap in caps
        if cap.supported
        for f in cap.analysis.run(snap, cap.scope)
    ]
    added, drift = _ledger.append_estimates(con, estimates)
    issues: tuple[Issue, ...] = ()
    if drift:
        issues = (
            Issue(
                IssueCode.BACKFILL_DRIFT,
                Severity.WARN,
                drift,
                f"{drift} answer(s) for {snap.as_of} differ from the ones logged earlier, "
                "because an upload dated on or before that day arrived later. "
                "The earlier answers stand.",
            ),
        )
        asked = {e.estimate_key for e in estimates}
        estimates = [
            e for e in _ledger.current_estimates(con, snap.as_of) if e.estimate_key in asked
        ]
    return RunReport(
        as_of=snap.as_of,
        snapshot_id=snap.snapshot_id,
        quality=QualityReport(issues),
        capabilities=tuple(caps),
        estimates=tuple(estimates),
        recommendations=tuple(_with_verdicts(con, _recommend(estimates))),
        newly_logged=added,
    )


def _finalise(
    finding: Finding, analysis: Analysis, snap: _ledger.Snapshot, cal: _calibration.Calibration
) -> Estimate:
    if finding.commitment is None:
        return Estimate(
            analysis.key, snap.as_of, snap.snapshot_id, finding, finding.value, IDENTITY
        )
    used = cal.for_(analysis.key, finding.commitment.stratum, finding.commitment.events)
    if used.n_scored == 0:
        finding = replace(finding, flags=finding.flags | {Flag.UNCALIBRATED})
    return Estimate(
        analysis.key,
        snap.as_of,
        snap.snapshot_id,
        finding,
        _calibration.correct(finding, used),
        used,
    )


def _recommend(estimates: list[Estimate]) -> list[Recommendation]:
    """Within a campaign, if the rank-1 segment's interval lies wholly on the better side of
    the rank-2 segment's and neither is THIN, recommend favouring it there."""
    ranked = sorted(
        (e for e in estimates if e.finding.rank in (1, 2)),
        key=lambda e: (_entity_key(e), e.finding.rank),
    )
    out = []
    for _, group in groupby(ranked, key=_entity_key):
        pair = list(group)
        if len(pair) != 2:
            continue
        first, second = pair
        if any(Flag.THIN in e.finding.flags for e in pair):
            continue
        metric = first.finding.metric
        better = Verdict.LOWER if metric.lower_is_better else Verdict.HIGHER
        if Verdict.compare(first.value, second.value) is not better:
            continue
        who = first.finding.subject.entity.label()
        a, b = (e.finding.subject.segment.label() for e in pair)
        action = (
            f'For "{who}", favour {a} over {b} ({metric.words} '
            f"{_value(metric, first.value.point)} vs {_value(metric, second.value.point)})."
        )
        rid = "r-" + _digest("favour_rank1", first.estimate_key, second.estimate_key)[:10]
        out.append(Recommendation(rid, action, (first.estimate_id, second.estimate_id)))
    return out


def _entity_key(e: Estimate) -> tuple[str, ...]:
    s = e.finding.subject
    return (
        str(e.analysis),
        s.entity.platform,
        s.entity.account_key,
        s.entity.level,
        s.entity.key,
        s.segment.breakdown.key,
    )


def _with_verdicts(
    con: duckdb.DuckDBPyConnection, recs: list[Recommendation]
) -> list[Recommendation]:
    verdicts = _ledger.decisions(con)
    return [replace(r, verdict=verdicts.get(r.recommendation_id, "pending")) for r in recs]


def track_record(
    con: duckdb.DuckDBPyConnection,
    *,
    as_of: date | None = None,
    by: Literal["stratum", "size"] = "stratum",
) -> list[ScorecardRow]:
    """Scored forecasts per analysis and stratum, or with by="size" per analysis and band
    of expected events (in `stratum`: "<1", "1-5", ... "1000+", or "unsized")."""
    ensure_schema(con)
    day = as_of or _ledger.snapshot(con).as_of
    return _calibration.scorecard(_ledger.scores(con, as_of=day), by=by)


def decide(
    con: duckdb.DuckDBPyConnection,
    recommendation_id: str,
    verdict: Literal["approved", "rejected"],
    *,
    as_of: date | None = None,
    note: str | None = None,
) -> Recommendation:
    """Re-derives the recommendation for `as_of` from the logged answers, records the
    verdict with the text shown."""
    ensure_schema(con)
    if as_of is None:
        row = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()
        as_of = row[0] if row else None
    if as_of is None:
        raise ValueError("nothing has been run yet; run `adperf run` first")
    recs = [
        r
        for r in _recommend(_ledger.current_estimates(con, as_of))
        if r.recommendation_id.startswith(recommendation_id)
    ]
    if len(recs) != 1:
        raise ValueError(f"no single recommendation {recommendation_id!r} as of {as_of}")
    rec = recs[0]
    _ledger.record_decision(con, rec.recommendation_id, verdict, rec.action, rec.basis, note)
    return replace(rec, verdict=verdict)


@dataclass(frozen=True)
class DatedRows:
    """What one day's export would have contained."""

    known_at: date
    platform: str
    breakdown: Breakdown
    frame: pd.DataFrame
    source_file: str


def replay(
    con: duckdb.DuckDBPyConnection,
    snapshots: Iterable[DatedRows],
    *,
    analyses: tuple[Analysis, ...] = ANALYSES,
) -> list[ScorecardRow]:
    """For each day in order: ingest that day's rows, then `run(as_of=day)`. Returns the
    track record as of the last day. Point `con` at a scratch warehouse."""
    last = None
    for day, batch in groupby(snapshots, key=lambda s: s.known_at):
        for s in batch:
            ingest_rows(
                con,
                s.frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )
        run(con, as_of=day, analyses=analyses)
        last = day
    return track_record(con, as_of=last) if last else []
