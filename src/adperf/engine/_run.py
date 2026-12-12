from __future__ import annotations

from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date
from itertools import groupby
from typing import TYPE_CHECKING, Literal

from adperf.contract.types import Code
from adperf.errors import Refusal

from . import _calibration, _capability, _ledger, _say
from ._analyses import ANALYSES
from ._capability import Analysis, Capability
from ._ingest import ingest_rows
from ._ledger import ensure_schema
from ._totals import CampaignTotal
from ._types import (
    IDENTITY,
    Breakdown,
    Decision,
    Estimate,
    Finding,
    Flag,
    Issue,
    IssueCode,
    Metric,
    QualityReport,
    Recommendation,
    ScorecardRow,
    Verdict,
    _digest,
)

if TYPE_CHECKING:
    import duckdb
    import pandas as pd


@dataclass(frozen=True)
class RunReport:
    as_of: date
    snapshot_id: str
    quality: QualityReport
    capabilities: tuple[Capability, ...]
    estimates: tuple[Estimate, ...]
    recommendations: tuple[Recommendation, ...]
    newly_logged: int

    @property
    def totals(self) -> tuple[Estimate, ...]:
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


def run(
    con: duckdb.DuckDBPyConnection,
    *,
    as_of: date | None = None,
    analyses: tuple[Analysis, ...] = ANALYSES,
) -> RunReport:
    ensure_schema(con)
    with _one_ledger_state(con) as reader:
        snap = _ledger.snapshot(con, as_of)
        caps = _capability.detect(_capability.profile(snap), analyses)
        with ThreadPoolExecutor(max_workers=1) as pool:
            fitted = pool.submit(_fit, reader, snap.as_of)
            found = [(cap, snap.findings(cap.analysis, cap.scope)) for cap in caps if cap.supported]
            cal = fitted.result()
        estimates = [
            _finalise(f, cap.analysis, snap, cal) for cap, findings in found for f in findings
        ]
        added, drift = _ledger.append_estimates(con, estimates)
        issues: tuple[Issue, ...] = ()
        if drift:
            issues = (
                Issue.of(
                    IssueCode.BACKFILL_DRIFT,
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
        recommendations = tuple(_with_verdicts(con, recommend(estimates)))
    return RunReport(
        as_of=snap.as_of,
        snapshot_id=snap.snapshot_id,
        quality=QualityReport(issues),
        capabilities=tuple(caps),
        estimates=tuple(estimates),
        recommendations=recommendations,
        newly_logged=added,
    )


LEDGER_STATE_ATTEMPTS = 8


def _begin_both(con: duckdb.DuckDBPyConnection, reader: duckdb.DuckDBPyConnection) -> bool:
    con.begin()
    try:
        reader.begin()
        return _ledger.ledger_mark(con) == _ledger.ledger_mark(reader)
    except BaseException:
        con.rollback()
        raise


@contextmanager
def _one_ledger_state(con: duckdb.DuckDBPyConnection) -> Iterator[duckdb.DuckDBPyConnection]:
    for _ in range(LEDGER_STATE_ATTEMPTS):
        reader = con.cursor()
        try:
            same = _begin_both(con, reader)
        except BaseException:
            reader.close()
            raise
        if same:
            break
        con.rollback()
        reader.close()
    else:
        raise RuntimeError("the ledger kept changing as the run started; run it again")
    try:
        yield reader
        con.commit()
    except BaseException:
        con.rollback()
        raise
    finally:
        reader.close()


def _fit(con: duckdb.DuckDBPyConnection, as_of: date) -> _calibration.Calibration:
    try:
        cal = _calibration.calibrate(_ledger.score_table(con, as_of=as_of, strictly_before=True))
        con.commit()
        return cal
    finally:
        con.close()


def _finalise(
    finding: Finding, analysis: Analysis, snap: _ledger.Snapshot, cal: _calibration.Calibration
) -> Estimate:
    commitment = finding.commitment
    if commitment is None:
        return Estimate(
            analysis.key, snap.as_of, snap.snapshot_id, finding, finding.value, IDENTITY
        )
    if finding.metric.is_count:
        finding = replace(finding, value=finding.value.whole())
    used = cal.for_(analysis.key, commitment.stratum, commitment.events)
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


Lead = Literal["clear", "thin", "too_close"]


def lead_of(first: Estimate, second: Estimate) -> Lead:
    if Flag.THIN in first.finding.flags or Flag.THIN in second.finding.flags:
        return "thin"
    better = Verdict.LOWER if first.finding.metric.lower_is_better else Verdict.HIGHER
    if Verdict.compare(first.value, second.value) is not better:
        return "too_close"
    return "clear"


def recommend(estimates: list[Estimate]) -> list[Recommendation]:
    ranked = sorted(
        (e for e in estimates if e.finding.rank in (1, 2)),
        key=lambda e: (entity_key(e), e.finding.rank),
    )
    out = []
    for _, group in groupby(ranked, key=entity_key):
        pair = list(group)
        if len(pair) != 2:
            continue
        first, second = pair
        if lead_of(first, second) != "clear":
            continue
        action = _say.favour(first, second).text
        rid = "r-" + _digest("favour_rank1", first.estimate_key, second.estimate_key)[:10]
        out.append(Recommendation(rid, action, (first.estimate_id, second.estimate_id)))
    return out


def entity_key(e: Estimate) -> tuple[str, ...]:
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
    ensure_schema(con)
    day = as_of or _ledger.snapshot(con).as_of
    return _calibration.scorecard_table(_ledger.score_table(con, as_of=day), by=by)


def decide(
    con: duckdb.DuckDBPyConnection,
    recommendation_id: str,
    verdict: Literal["pending", "approved", "rejected"],
    *,
    as_of: date | None = None,
    note: str | None = None,
) -> Decision:
    ensure_schema(con)
    if as_of is None:
        as_of = _ledger.latest_estimates_day(con)
    if as_of is None:
        raise ValueError("nothing has been run yet; run `adperf run` first")
    recs = [
        r
        for r in recommend(_ledger.current_estimates(con, as_of))
        if r.recommendation_id.startswith(recommendation_id)
    ]
    if len(recs) != 1:
        raise ValueError(f"no single recommendation {recommendation_id!r} as of {as_of}")
    rec = recs[0]
    current = _ledger.decisions(con).get(rec.recommendation_id, "pending")
    if current == verdict:
        return Decision(replace(rec, verdict=verdict), "already_recorded")
    if verdict == "pending":
        _ledger.clear_decision(con, rec.recommendation_id)
    elif current == "pending":
        _ledger.record_decision(con, rec.recommendation_id, verdict, rec.action, rec.basis, note)
    else:
        raise Refusal(
            Code.already_decided,
            f"Recommendation {rec.recommendation_id} is already {current}.",
            field="verdict",
        )
    return Decision(replace(rec, verdict=verdict), "recorded")


@dataclass(frozen=True)
class DatedRows:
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
