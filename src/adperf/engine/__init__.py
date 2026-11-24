"""adperf.engine: the public surface. The CLI is a thin shell over these functions.

    ingest_export / ingest_rows   data in, checked, appended to the ledger
    capabilities                  what the data supports, and what is missing
    run                           analyses -> corrected estimates -> logged -> recommendations
    explain                       one estimate, in plain language, from its own row
    track_record                  how past predictions did
    decide                        approve / reject a recommendation
    replay                        run the engine day by day over dated snapshots

Every function takes the day it is answering for. Nothing in here reads the wall clock.
"""

from __future__ import annotations

import hashlib
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import pandas as pd

from . import _analyses, _calibration, _changes, _ledger
from ._analyses import (
    ANALYSES,
    Analysis,
    CampaignTotal,
    Capability,
    DelayForecast,
    SegmentRanking,
)
from ._changes import ChangeDetection
from ._ledger import ensure_schema
from ._types import (
    DIMENSIONS,
    IDENTITY,
    TOTAL,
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
    Segment,
    Severity,
    Verdict,
    _digest,
)

if TYPE_CHECKING:
    import duckdb

    from adperf.mapping import PlatformMapping

# --------------------------------------------------------------------------- ingest


@dataclass(frozen=True)
class UploadReport:
    upload_id: str
    known_at: date
    breakdown: Breakdown
    rows: int  # 0 when the identical upload was already loaded
    matched: dict[str, str]
    quality: QualityReport


class UploadBlocked(ValueError):
    """The file was refused and nothing was written. `.report` says why."""

    def __init__(self, report: UploadReport, duplicates: pd.Series | None = None) -> None:
        super().__init__("; ".join(i.detail for i in report.quality.issues
                                   if i.severity is Severity.BLOCK))
        self.report = report
        self.duplicates = duplicates


_TEXT = ("account_id", "campaign_id", "campaign_name", "ad_id", "ad_name", "currency")


def _cell_duplicates(frame: pd.DataFrame) -> pd.Series:
    key = pd.DataFrame({
        "date": frame["date"],
        "account": frame["account_id"].fillna(""),
        "campaign": frame["campaign_id"].fillna(frame["campaign_name"]).fillna(""),
        "ad": frame["ad_id"].fillna(frame["ad_name"]).fillna(""),
        "segment": frame["segment"],
    })
    return key.duplicated(keep=False)


def ingest_export(
    con: duckdb.DuckDBPyConnection,
    file: Path,
    *,
    platform: str,
    known_at: date,
    currency: str | None = None,
    mapping: PlatformMapping | None = None,
    dimensions: dict[str, str] | None = None,
) -> UploadReport:
    """Boundary for files: decode and map, archive the original, then `ingest_rows`.

    `dimensions` maps a dimension name to the header that holds it (`--dimension`).
    """
    from adperf.config import get_settings
    from adperf.mapping import load_mapping, map_export

    mapping = mapping or load_mapping(platform)
    if dimensions:
        mapping = mapping.with_dimensions(dimensions)
    raw = file.read_bytes()
    archive = get_settings().raw_dir / "upload_csv" / known_at.isoformat() / "originals"
    archive.mkdir(parents=True, exist_ok=True)
    original = archive / f"{hashlib.sha256(raw).hexdigest()[:12]}-{file.name}"
    if not original.exists():
        shutil.copyfile(file, original)

    mapped = map_export(raw, platform, currency=currency, mapping=mapping)
    if mapped.frame.empty:
        raise ValueError(f"{file.name}: no dated rows after mapping")
    issues = [
        Issue(IssueCode.UNPARSED_NUMBERS, Severity.WARN, n,
              f'{n} cell(s) in "{header}" were not numbers, e.g. "{example}"')
        for header, (n, example) in mapped.unparsed.items()
    ]
    if mapped.dropped_rows:
        issues.append(Issue(IssueCode.DROPPED_ROWS, Severity.INFO, mapped.dropped_rows,
                            f"{mapped.dropped_rows} total or undated row(s) were dropped"))
    if not mapped.unmatched.empty:
        names = list(mapped.unmatched.columns)
        issues.append(Issue(IssueCode.UNKNOWN_HEADERS, Severity.INFO, len(names),
                            "ignored columns: " + ", ".join(f'"{n}"' for n in names)))
    breakdown = Breakdown(tuple(mapped.dimensions))  # type: ignore[arg-type]
    try:
        return ingest_rows(
            con, mapped.frame, platform=mapping.platform, breakdown=breakdown,
            known_at=known_at, source_file=file.name, matched=mapped.matched,
            parse_issues=QualityReport(tuple(issues)),
        )
    except UploadBlocked as blocked:
        if blocked.duplicates is None or mapped.unmatched.empty:
            raise
        raise _name_the_split(blocked, mapped.unmatched) from None


def _name_the_split(blocked: UploadBlocked, unmatched: pd.DataFrame) -> UploadBlocked:
    """Guess which unmapped column splits the colliding rows, and say how to map it."""
    dup = unmatched[blocked.duplicates.to_numpy()]
    varying = [c for c in dup.columns if dup[c].nunique() > 1]
    if not varying:
        return blocked
    header = varying[0]
    name = header.strip().casefold().replace(" ", "_")
    if name not in DIMENSIONS:
        name = "x_" + name
    issues = tuple(
        replace(i, detail=i.detail.replace(
            "The file is split by a column that was not mapped.",
            f'The file is split by a column that was not mapped ("{header}"?). '
            f'Map it with --dimension {name}="{header}" and upload again.',
        ))
        for i in blocked.report.quality.issues
    )
    report = replace(blocked.report, quality=QualityReport(issues))
    return UploadBlocked(report, blocked.duplicates)


def ingest_rows(
    con: duckdb.DuckDBPyConnection,
    frame: pd.DataFrame,
    *,
    platform: str,
    breakdown: Breakdown,
    known_at: date,
    source_file: str,
    matched: dict[str, str] | None = None,
    parse_issues: QualityReport | None = None,
) -> UploadReport:
    """The one way rows enter the ledger. `ingest_export` and `replay` both end here.

    `frame` has the delivery columns it knows (missing ones are empty) and one column per
    dimension of `breakdown`. Raises UploadBlocked if two rows share a cell key.
    """
    ensure_schema(con)
    missing = [d for d in breakdown.dims if d not in frame.columns]
    if missing or "date" not in frame.columns:
        raise ValueError(f"rows need a date column and the breakdown columns {missing}")
    rows = pd.DataFrame(index=frame.index)
    for col, _, role in _ledger.DELIVERY_SCHEMA:
        if col in frame.columns:
            rows[col] = frame[col]
        elif role == "measure":
            rows[col] = float("nan")
        else:
            rows[col] = None
    rows["date"] = pd.to_datetime(rows["date"]).dt.date
    for col in _TEXT:
        rows[col] = rows[col].map(lambda v: None if pd.isna(v) else str(v)).astype(object)
    for col in _ledger.MEASURES:
        rows[col] = pd.to_numeric(rows[col], errors="coerce").astype("float64")
    rows["platform"] = platform
    rows["breakdown"] = breakdown.key
    values = frame[list(breakdown.dims)].astype(str) if breakdown.dims else None
    rows["segment"] = (
        [Segment(breakdown, tuple(v)).key for v in values.itertuples(index=False)]
        if values is not None else ""
    )
    rows["known_at"] = known_at
    rows = rows.reset_index(drop=True)

    issues = list(parse_issues.issues if parse_issues else ())
    dup = _cell_duplicates(rows)
    if dup.any():
        issues.append(Issue(
            IssueCode.UNMAPPED_BREAKDOWN, Severity.BLOCK, int(dup.sum()),
            f"{int(dup.sum())} rows share a day and an ad with another row. The file is split "
            "by a column that was not mapped. Map it with --dimension name=Header and "
            "upload again.",
        ))
    bad = (rows["clicks"] > rows["impressions"]) | (rows[list(_ledger.MEASURES)] < 0).any(axis=1)
    if bad.any():
        issues.append(Issue(IssueCode.IMPOSSIBLE_COUNTS, Severity.WARN, int(bad.sum()),
                            f"{int(bad.sum())} row(s) have more clicks than impressions or a "
                            f"negative count, e.g. {rows[bad].iloc[0]['date']}"))
    currencies = rows["currency"].dropna().unique()
    if len(currencies) > 1:
        issues.append(Issue(IssueCode.MIXED_CURRENCY, Severity.WARN, len(currencies),
                            "rows are in several currencies: " + ", ".join(sorted(currencies))))
    quality = QualityReport(tuple(issues))

    digest = hashlib.sha256()
    digest.update(pd.util.hash_pandas_object(rows, index=False).to_numpy().tobytes())
    digest.update(f"{platform}|{breakdown.key}|{known_at.isoformat()}".encode())
    upload_id = digest.hexdigest()[:16]
    report = UploadReport(upload_id, known_at, breakdown, 0, matched or {}, quality)
    if quality.blocked:
        raise UploadBlocked(report, dup)
    rows["upload_id"] = upload_id
    written = _ledger.append_upload(
        con, frame=rows, breakdown=breakdown, known_at=known_at, upload_id=upload_id,
        platform=platform, source_file=source_file, matched=matched or {}, quality=quality,
    )
    return replace(report, rows=written)


# --------------------------------------------------------------------------- run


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
        size = {e.finding.subject.entity: e.value.point for e in mine
                if e.finding.metric is Metric.CONVERSIONS}
        return tuple(sorted(mine, key=lambda e: (-size.get(e.finding.subject.entity, 0.0),
                                                 e.finding.subject.entity,
                                                 e.finding.metric is Metric.CPA)))


def capabilities(con: duckdb.DuckDBPyConnection, *, as_of: date | None = None) -> list[Capability]:
    ensure_schema(con)
    snap = _ledger.snapshot(con, as_of)
    return _analyses.detect(_analyses.profile(snap), ANALYSES)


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
    caps = _analyses.detect(_analyses.profile(snap), analyses)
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
        issues = (Issue(
            IssueCode.BACKFILL_DRIFT, Severity.WARN, drift,
            f"{drift} answer(s) for {snap.as_of} differ from the ones logged earlier, because an "
            "upload dated on or before that day arrived later. The earlier answers stand.",
        ),)
        asked = {e.estimate_key for e in estimates}
        estimates = [e for e in _ledger.current_estimates(con, snap.as_of)
                     if e.estimate_key in asked]
    return RunReport(
        as_of=snap.as_of,
        snapshot_id=snap.snapshot_id,
        quality=QualityReport(issues),
        capabilities=tuple(caps),
        estimates=tuple(estimates),
        recommendations=tuple(_with_verdicts(con, _recommend(estimates))),
        newly_logged=added,
    )


def _finalise(finding: Finding, analysis: Analysis, snap: _ledger.Snapshot,
              cal: _calibration.Calibration) -> Estimate:
    if finding.commitment is None:
        return Estimate(analysis.key, snap.as_of, snap.snapshot_id, finding, finding.value,
                        IDENTITY)
    used = cal.for_(analysis.key, finding.commitment.stratum)
    if used.n_scored == 0:
        finding = replace(finding, flags=finding.flags | {Flag.UNCALIBRATED})
    return Estimate(analysis.key, snap.as_of, snap.snapshot_id, finding,
                    _calibration.correct(finding, used), used)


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
        action = (f'For "{who}", favour {a} over {b} ({metric.words} '
                  f"{_value(metric, first.value.point)} vs {_value(metric, second.value.point)}).")
        rid = "r-" + _digest("favour_rank1", first.estimate_key, second.estimate_key)[:10]
        out.append(Recommendation(rid, action, (first.estimate_id, second.estimate_id)))
    return out


def _entity_key(e: Estimate) -> tuple[str, ...]:
    s = e.finding.subject
    return (str(e.analysis), s.entity.platform, s.entity.account_key, s.entity.level,
            s.entity.key, s.segment.breakdown.key)


def _with_verdicts(con: duckdb.DuckDBPyConnection,
                   recs: list[Recommendation]) -> list[Recommendation]:
    verdicts = _ledger.decisions(con)
    return [replace(r, verdict=verdicts.get(r.recommendation_id, "pending")) for r in recs]


# --------------------------------------------------------------------------- explain, score, decide


@dataclass(frozen=True)
class Explanation:
    headline: str
    because: tuple[str, ...]
    caveats: tuple[str, ...]
    track_record: str | None

    @property
    def text(self) -> str:
        lines = [self.headline, *(f"  - {b}" for b in self.because)]
        lines += [f"  ! {c}" for c in self.caveats]
        if self.track_record:
            lines.append(f"  Track record: {self.track_record}")
        return "\n".join(lines)


def _n(x: object) -> str:
    return f"{float(x):,.0f}"  # type: ignore[arg-type]


def _pct(x: object) -> str:
    return f"{float(x):.2%}"  # type: ignore[arg-type]


def _money(x: object) -> str:
    return f"{float(x):,.2f}"  # type: ignore[arg-type]


def _value(metric: Metric, x: float) -> str:
    return _money(x) if metric is Metric.CPA else _pct(x)


#: One template per Step.code. A test walks ANALYSES and fails on a missing one.
STEP_TEMPLATES = {
    "delay.seen": lambda v: (
        f"{_n(v['seen'])} conversions had arrived {v['age']} day(s) after delivery."
        if float(v["seen"]) else
        f"No conversion has arrived yet, {v['age']} day(s) after delivery."
    ),
    "delay.share": lambda v: (
        f"By this age the campaign has usually seen {float(v['share']):.0%} of its count at the "
        f"horizon (from {_n(v['own_conversions'])} of its own conversions, pulled toward the "
        f"{float(v['pooled_share']):.0%} seen across all campaigns)."
    ),
    "delay.rate": lambda v: (
        f"Its {_n(v['clicks'])} clicks at the campaign's usual {_pct(v['rate'])} conversions "
        f"per click would bring about {float(v['expected']):,.1f}."
    ),
    "delay.forecast": lambda v: f"Weighing the two: {float(v['point']):,.1f} conversions by "
                                f"day {v['horizon']}.",
    "delay.cost": lambda v: (
        f"At that count the day's cost per conversion is {float(v['cpa_forecast']):,.2f}, not "
        f"the {float(v['cpa_now']):,.2f} it shows today." if v.get("cpa_now") is not None
        else f"At that count the day's cost per conversion would be "
             f"{float(v['cpa_forecast']):,.2f}. Today it cannot be computed."
    ),
    "total.days": lambda v: (
        f"{v['days']} recent day(s) are still missing late conversions. {_n(v['seen'])} have "
        f"arrived so far, and the forecasts of those days add up to {float(v['point']):,.1f} "
        f"by day {v['horizon']}."
    ),
    "total.together": lambda v: (
        f"This campaign's days tend to miss in the same direction (correlation "
        f"{float(v['rho']):.2f}, learned from its matured days), so the range is wider than "
        f"the {_n(v['alone_lo'])} to {_n(v['alone_hi'])} it would be if each day missed on "
        "its own." if float(v["rho"]) > 0 else
        "Matured days show no tendency to miss in the same direction, so the days' ranges "
        "are combined as independent."
    ),
    "total.cost": lambda v: (
        f"{float(v['spend']):,.2f} was spent over these days: {float(v['cpa_forecast']):,.2f} "
        f"per conversion once late ones arrive, not the {float(v['cpa_now']):,.2f} it shows "
        "today."
    ),
    "ranking.cell": lambda v: f"{_n(v['n'])} {v['num']} from {_n(v['d'])} {v['den']} in this "
                              f"cell ({_pct(v['rate'])}).",
    "ranking.cost": lambda v: (
        f"{_n(v['conversions'])} conversions from {_money(v['spend'])} of spend in this cell"
        + (f" ({_money(float(v['spend']) / float(v['conversions']))} each)."
           if float(v["conversions"]) else ".")
    ),
    "ranking.pooled": lambda v: (
        f"Its overall rate and the segment's overall rate predict {_pct(v['expected'])} "
        f"here (a prior worth {_n(v['k'])} {v.get('den', 'trials')})."
    ),
    "ranking.cost_pooled": lambda v: (
        f"The campaign's overall cost per conversion and the segment's predict "
        f"{_money(v['expected'])} here (a prior worth {_money(v['k'])} of spend)."
    ),
    "ranking.shrunk": lambda v: f"The estimate puts {float(v['weight']):.0%} of its weight on "
                                "the cell's own data.",
    "ranking.matured": lambda v: (
        f"Recent days are still missing late conversions, so their {v['den']} count as "
        f"{_n(v['effective'])} in all: the share that has usually converted by that age."
    ),
    "ranking.drift": lambda v: (
        f"Rates in this breakdown move by about {float(v['relative_sd']):.0%} from one period "
        "to the next beyond chance, so the range for next week allows for that."
    ),
    "ranking.forecast": lambda v: (
        f"Over the next {v['days']} days, at about {_n(v.get('exposure', v['trials']))} "
        f"{v['den']}, it should land in the range given."
    ),
    **_changes.STEP_TEMPLATES,
}

FLAG_TEMPLATES = {
    Flag.THIN: "Little data in this cell; the estimate is mostly the pooled answer.",
    Flag.IMMATURE: "Recent days are still missing late conversions.",
    Flag.UNCALIBRATED: "No earlier forecast of this kind has been scored yet.",
    Flag.NO_OWN_CURVE: "This campaign has no matured history; the pooled delay curve was used.",
}


def _days(f: Finding) -> str:
    t = f.commitment.target  # type: ignore[union-attr]
    if t.date_from == t.date_to:
        return f"{t.date_from:%d %b}"
    return f"{t.date_from:%d %b} to {t.date_to:%d %b}"


def explain(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Explanation:
    """Rendered from the estimate's own row plus the quality reports of the uploads it
    names. Reads no delivery data, so the explanation of a past answer cannot drift."""
    ensure_schema(con)
    est = _ledger.get_estimate(con, estimate_id)
    f, v = est.finding, est.value
    who, seg = f.subject.entity.label(), f.subject.segment.label()
    level = f"{v.level:.0%}"
    words = f.metric.words

    def fmt(x: float) -> str:
        return _value(f.metric, x)

    window = f"{f.evidence.date_from:%d %b} to {f.evidence.date_to:%d %b}"
    if est.analysis.name == ChangeDetection().key.name:
        headline = _changes.headline(f)
    elif f.commitment and f.metric is Metric.CPA and not f.subject.segment.values:
        headline = (f"{who}, {_days(f)}: cost per conversion about {v.point:,.2f} once late "
                    f"conversions arrive ({level} range {v.lo:,.2f} to {v.hi:,.2f}). "
                    f"{f.commitment.baselines['naive']:,.2f} so far.")
    elif f.commitment and f.metric.denominator:
        c = f.commitment
        headline = (f"For {who}, {seg}: {words} from {c.target.date_from:%d %b} to "
                    f"{c.target.date_to:%d %b} about {fmt(v.point)} ({level} range "
                    f"{fmt(v.lo)} to {fmt(v.hi)}). {fmt(c.baselines['naive'])} so far.")
    elif f.commitment:
        seen = f.commitment.baselines["naive"]
        # A campaign total covers several days; its horizon counts from the last of them.
        h = (f.commitment.target.resolves_on - f.commitment.target.date_to).days
        headline = (f"{who}, {_days(f)}: about {v.point:,.0f} conversions by day {h} "
                    f"({_analyses.horizon_name(h)} forecast; {level} range {v.lo:,.0f} to "
                    f"{v.hi:,.0f}). {seen:,.0f} so far.")
    elif Flag.THIN in f.flags and f.metric.lower_is_better:
        needs = next(s.values["needs"] for s in f.evidence.steps if s.code == "ranking.cost")
        headline = (f"For {who}, {seg}: not enough data yet for a {words}. "
                    f"{f.evidence.events:,.0f} conversions from {window}; it takes "
                    f"{_n(needs)}.")
    else:
        headline = (f"For {who}, {seg} ranks {f.rank} on {words}: {fmt(v.point)} from "
                    f"{window} ({level} range {fmt(v.lo)} to {fmt(v.hi)}).")
    because = tuple(STEP_TEMPLATES[s.code](s.values) for s in f.evidence.steps)
    caveats = tuple(FLAG_TEMPLATES[fl] for fl in sorted(f.flags, key=lambda x: x.value))
    quality = _ledger.upload_quality(con, f.evidence.upload_ids)
    caveats += tuple(i.detail for i in quality.issues if i.severity is Severity.WARN)
    cal = est.calibration
    record = None
    if f.commitment and cal.n_scored:
        record = (f"of {cal.n_scored} earlier forecasts made at {f.commitment.stratum}, "
                  f"{cal.coverage_before or 0:.0%} landed inside their range. This one was "
                  f"scaled by {cal.bias:.2f} and its range widened x{cal.widen:.2f}.")
    return Explanation(headline, because, caveats, record)


def track_record(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> list[ScorecardRow]:
    ensure_schema(con)
    day = as_of or _ledger.snapshot(con).as_of
    return _calibration.scorecard(_ledger.scores(con, as_of=day))


def decide(con: duckdb.DuckDBPyConnection, recommendation_id: str,
           verdict: Literal["approved", "rejected"], *, as_of: date | None = None,
           note: str | None = None) -> Recommendation:
    """Re-derives the recommendation for `as_of` from the logged answers, records the
    verdict with the text shown."""
    ensure_schema(con)
    if as_of is None:
        row = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()
        as_of = row[0] if row else None
    if as_of is None:
        raise ValueError("nothing has been run yet; run `adperf run` first")
    recs = [r for r in _recommend(_ledger.current_estimates(con, as_of))
            if r.recommendation_id.startswith(recommendation_id)]
    if len(recs) != 1:
        raise ValueError(f"no single recommendation {recommendation_id!r} as of {as_of}")
    rec = recs[0]
    _ledger.record_decision(con, rec.recommendation_id, verdict, rec.action, rec.basis, note)
    return replace(rec, verdict=verdict)


@dataclass(frozen=True)
class Change:
    """One campaign's change: its logged answer, the call, its sentence, and the path below
    it (the day and the segments that moved it)."""

    estimate: Estimate
    call: Literal["shift", "steady", "too_early"]
    headline: str
    path: tuple[str, ...]


@dataclass(frozen=True)
class ChangeReport:
    as_of: date
    window: tuple[date, date]
    before: tuple[date, date]
    total_before: float
    total: float
    still_to_arrive: float
    #: campaigns that moved the total beyond noise, with their part, largest first
    drivers: tuple[tuple[str, float], ...]
    #: real shifts first, then too early, then steady; each by the size of its move
    campaigns: tuple[Change, ...]
    unmet: tuple[str, ...]

    @property
    def summary(self) -> tuple[str, ...]:
        if not self.campaigns:
            return ()
        (a, b), (c, d) = self.window, self.before
        change = _changes.change_pct(self.total_before, self.total)
        lines = [f"as of {self.as_of}: {a:%d %b} to {b:%d %b} against {c:%d %b} to {d:%d %b}, "
                 "conversions by day 7 after delivery",
                 f"All campaigns: {self.total:,.0f} against {self.total_before:,.0f} ({change})"
                 + (f", {self.still_to_arrive:,.0f} of them still to arrive."
                    if self.still_to_arrive >= 0.5 else ".")]
        if self.drivers:
            lines.append("  Most of the change came from " + ", ".join(
                f"{name} ({part:+,.0f})" for name, part in self.drivers[:3]) + ".")
        else:
            lines.append("  No campaign moved it beyond normal variation.")
        count = {k: sum(c.call == k for c in self.campaigns) for k in
                 ("shift", "too_early", "steady")}
        lines.append(f"  {count['shift']} real shift(s), {count['too_early']} too early to "
                     f"tell, {count['steady']} within normal variation.")
        return tuple(lines)


def changes(con: duckdb.DuckDBPyConnection, *, as_of: date | None = None,
            since: date | None = None) -> ChangeReport:
    """What moved from `since` to `as_of` against the same number of days before, per
    campaign and in total, and whether each move is a real shift. The campaign answers and
    their next-window forecasts are logged like any other, so the calls get scored."""
    ensure_schema(con)
    day = _ledger.snapshot(con, as_of).as_of
    days = (day - since).days + 1 if since else 7
    if days < 1:
        raise ValueError(f"--since {since} is after the day answered, {day}")
    analysis = ChangeDetection(window_days=days)
    report = run(con, as_of=day, analyses=(analysis,))
    answers = [e for e in report.estimates if not e.is_prediction]
    rank = {"shift": 0, "too_early": 1, "steady": 2}
    items = sorted(
        (Change(e, _changes.call_of(e.finding), _changes.headline(e.finding),
                _changes.path(e.finding)) for e in answers),
        key=lambda c: (rank[c.call], -abs(_changes.moved(c.estimate.finding)),
                       c.estimate.finding.subject.entity))
    before, total, late, drivers = _changes.summarise([e.finding for e in answers])
    start = day - timedelta(days=days - 1)
    return ChangeReport(
        as_of=day, window=(start, day),
        before=(start - timedelta(days=days), start - timedelta(days=1)),
        total_before=before, total=total, still_to_arrive=late,
        drivers=tuple((e.label(), part) for e, part in drivers),
        campaigns=tuple(items),
        unmet=tuple(dict.fromkeys(u for c in report.capabilities for u in c.unmet)),
    )


# --------------------------------------------------------------------------- time travel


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
            ingest_rows(con, s.frame, platform=s.platform, breakdown=s.breakdown,
                        known_at=s.known_at, source_file=s.source_file)
        run(con, as_of=day, analyses=analyses)
        last = day
    return track_record(con, as_of=last) if last else []


__all__ = [
    "ANALYSES",
    "DIMENSIONS",
    "TOTAL",
    "Breakdown",
    "CampaignTotal",
    "Capability",
    "Change",
    "ChangeDetection",
    "ChangeReport",
    "DatedRows",
    "DelayForecast",
    "Estimate",
    "Explanation",
    "Flag",
    "IssueCode",
    "Metric",
    "Recommendation",
    "RunReport",
    "ScorecardRow",
    "SegmentRanking",
    "UploadBlocked",
    "UploadReport",
    "capabilities",
    "changes",
    "decide",
    "ensure_schema",
    "explain",
    "ingest_export",
    "ingest_rows",
    "replay",
    "run",
    "track_record",
]
