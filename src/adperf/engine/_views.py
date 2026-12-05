from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from adperf import __version__
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnalysisRef,
    AvailableGroup,
    CapabilitiesPayload,
    CapabilityRow,
    Envelope,
    Estimated,
    ExplainPayload,
    Flag,
    ForecastClaim,
    Group,
    Issue,
    Range,
    RankedClaim,
    Rec,
    RunPayload,
    Say,
    ScopeRef,
    SegmentRef,
    Subject,
    Supported,
    Unavailable,
    UnavailableGroup,
    VersionPayload,
)

from . import _capability, _ledger, _say
from ._analyses import ANALYSES
from ._ledger import ensure_schema
from ._run import RunReport
from ._types import AnalysisKey, Entity, Estimate, Interval, Recommendation, Segment, Unmet

if TYPE_CHECKING:
    import duckdb


def analysis_ref(key: AnalysisKey) -> AnalysisRef:
    return AnalysisRef(name=key.name, version=key.version, params=key.params)


def subject(entity: Entity) -> Subject:
    return Subject(
        platform=entity.platform, level=entity.level, key=entity.key, name=entity.label()
    )


def segment_ref(segment: Segment) -> SegmentRef:
    return SegmentRef(breakdown=segment.breakdown.key, values=list(segment.values))


def range_of(v: Interval) -> Range:
    return Range(point=v.point, lo=v.lo, hi=v.hi, level=v.level)


def unavailable(u: Unmet) -> Unavailable:
    say, steps = _say.unmet(u)
    return Unavailable(state="unavailable", reason=u.code.value, say=say, next_steps=list(steps))


def _flags(est: Estimate) -> list[Flag]:
    return [f.value for f in sorted(est.finding.flags, key=lambda x: x.value)]  # type: ignore[misc]


def forecast_claim(est: Estimate) -> ForecastClaim:
    f, c = est.finding, est.finding.commitment
    if c is None:
        raise ValueError(f"estimate {est.estimate_id} makes no forecast")
    return ForecastClaim(
        kind="forecast",
        subject=subject(f.subject.entity),
        metric=f.metric.name.lower(),  # type: ignore[arg-type]
        segment=segment_ref(f.subject.segment),
        number=Estimated(
            state="estimated",
            estimate_id=est.estimate_id,
            value=range_of(est.value),
            so_far=c.baselines["naive"],
            resolves_on=c.target.resolves_on,
            flags=_flags(est),
            say=_say.headline(est),
        ),
    )


def ranked_claim(est: Estimate) -> RankedClaim:
    f = est.finding
    if f.rank is None:
        raise ValueError(f"estimate {est.estimate_id} has no rank")
    return RankedClaim(
        kind="ranked",
        subject=subject(f.subject.entity),
        metric=f.metric.name.lower(),  # type: ignore[arg-type]
        segment=segment_ref(f.subject.segment),
        estimate_id=est.estimate_id,
        rank=f.rank,
        value=range_of(est.value),
        flags=_flags(est),
        say=_say.headline(est),
    )


def rec(r: Recommendation) -> Rec:
    return Rec(
        recommendation_id=r.recommendation_id,
        verdict=r.verdict,
        say=Say(code="rec.favour", text=r.action),
        basis=list(r.basis),
    )


def run_view(report: RunReport, *, show: int) -> Envelope[RunPayload]:
    totals = report.totals
    led = {e.estimate_id for e in totals}
    total_analyses = {e.analysis for e in totals}
    groups: list[Group] = []
    for analysis in dict.fromkeys(c.analysis for c in report.capabilities):
        if analysis.key in total_analyses:
            continue
        mine = [e for e in report.estimates if e.analysis == analysis.key]
        forecasts = [e for e in mine if e.is_prediction and e.estimate_id not in led]
        answers = [e for e in mine if not e.is_prediction]
        ref, title = analysis_ref(analysis.key), analysis.title
        if forecasts:
            groups.append(
                AvailableGroup(
                    kind="available",
                    what="forecasts",
                    analysis=ref,
                    title=title,
                    count=len(forecasts),
                    claims=[forecast_claim(e) for e in forecasts[:show]],
                )
            )
        if answers:
            groups.append(
                AvailableGroup(
                    kind="available",
                    what="answers",
                    analysis=ref,
                    title=title,
                    count=len(answers),
                    claims=[ranked_claim(e) for e in answers[:show]],
                )
            )
        if not forecasts:
            unmet = dict.fromkeys(
                u for c in report.capabilities if c.analysis == analysis for u in c.unmet
            )
            for u in unmet:
                bad = unavailable(u)
                groups.append(
                    UnavailableGroup(
                        kind="unavailable",
                        analysis=ref,
                        title=title,
                        reason=bad.reason,
                        say=bad.say,
                        next_steps=bad.next_steps,
                    )
                )
    return Envelope[RunPayload](
        contract=CONTRACT_VERSION,
        command="run",
        as_of=report.as_of,
        data=RunPayload(
            quality=[
                Issue(code=i.code.value, severity=i.severity.value, count=i.count, detail=i.detail)  # type: ignore[arg-type]
                for i in report.quality.issues
            ],
            totals=[forecast_claim(e) for e in totals],
            groups=groups,
            recommendations=[rec(r) for r in report.recommendations],
            newly_logged=report.newly_logged,
        ),
    )


def explain_view(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Envelope[ExplainPayload]:
    ensure_schema(con)
    est = _ledger.get_estimate(con, estimate_id)
    quality = _ledger.upload_quality(con, est.finding.evidence.upload_ids)
    return Envelope[ExplainPayload](
        contract=CONTRACT_VERSION,
        command="explain",
        as_of=est.as_of,
        data=_say.explanation_of(est, quality.issues),
    )


def capabilities_view(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[CapabilitiesPayload]:
    ensure_schema(con)
    snap = _ledger.snapshot(con, as_of)
    rows = []
    for cap in _capability.detect(_capability.profile(snap), ANALYSES):
        ref = analysis_ref(cap.analysis.key)
        scope = ScopeRef(level=cap.scope.level, breakdown=cap.scope.breakdown.key)
        states: list[Supported | Unavailable] = (
            [Supported(state="supported")] if cap.supported else [unavailable(u) for u in cap.unmet]
        )
        rows += [
            CapabilityRow(analysis=ref, title=cap.analysis.title, scope=scope, availability=a)
            for a in states
        ]
    return Envelope[CapabilitiesPayload](
        contract=CONTRACT_VERSION,
        command="capabilities",
        as_of=snap.as_of,
        data=CapabilitiesPayload(capabilities=rows),
    )


def version_view(as_of: date) -> Envelope[VersionPayload]:
    return Envelope[VersionPayload](
        contract=CONTRACT_VERSION,
        command="version",
        as_of=as_of,
        data=VersionPayload(
            contract=CONTRACT_VERSION,
            engine=__version__,
            analyses=[analysis_ref(a.key) for a in ANALYSES],
        ),
    )
