from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date
from itertools import groupby
from typing import TYPE_CHECKING

from adperf import __version__
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnalysisRef,
    AvailableGroup,
    BriefPayload,
    CampaignPayload,
    CampaignRow,
    CapabilitiesPayload,
    CapabilityRow,
    Change,
    ChangesPayload,
    ChangeTotals,
    Clear,
    Confidence,
    DayForecast,
    DaysGroup,
    DecisionAnswer,
    Driver,
    Effect,
    Envelope,
    Estimated,
    ExplainPayload,
    Figure,
    Flag,
    FollowUp,
    ForecastClaim,
    Group,
    HomePayload,
    InRange,
    Issue,
    Lead,
    MatchedField,
    MedianError,
    Noise,
    NothingScored,
    Pick,
    PickSide,
    PlatformChoice,
    Range,
    RankedClaim,
    Reason,
    Rec,
    RunPayload,
    Say,
    ScopeRef,
    Scored,
    SegmentCut,
    SegmentRef,
    SegmentsPayload,
    Settled,
    ShiftChange,
    SteadyChange,
    Subject,
    Supported,
    Table,
    TooEarlyChange,
    TrackRecordPayload,
    TrackRecordRow,
    Unavailable,
    UnavailableGroup,
    Unclear,
    UploadCommitted,
    UploadPreview,
    UploadRow,
    UploadsPayload,
    Verdict,
    VersionPayload,
    Volume,
    Window,
)
from adperf.errors import AllRetracted, EmptyLedger
from adperf.platforms import PLATFORM_NAMES, PLATFORMS

from . import _calibration, _capability, _ledger, _say
from . import _change_report as engine_change
from ._analyses import ANALYSES
from ._brief import Brief
from ._brief import FollowUp as EngineFollowUp
from ._brief import Pick as EnginePick
from ._capability import Analysis
from ._change_report import ChangeReport
from ._ingest import PreparedUpload, UploadReport
from ._ledger import ensure_schema
from ._run import RunReport, entity_key, lead_of, recommend
from ._types import (
    AnalysisKey,
    Decision,
    Entity,
    Estimate,
    Interval,
    Metric,
    PreviewLevel,
    QualityReport,
    Recommendation,
    ScorecardRow,
    Segment,
    Unmet,
)
from ._types import Reason as ReasonKind

if TYPE_CHECKING:
    import duckdb


def analysis_ref(key: AnalysisKey) -> AnalysisRef:
    return AnalysisRef(name=key.name, version=key.version, params=key.params)


def subject(entity: Entity) -> Subject:
    return Subject(
        platform=entity.platform,
        account_key=entity.account_key,
        level=entity.level,
        key=entity.key,
        name=entity.label(),
    )


def segment_ref(segment: Segment) -> SegmentRef:
    return SegmentRef(breakdown=segment.breakdown.key, values=list(segment.values))


def range_of(v: Interval) -> Range:
    return Range(point=v.point, lo=v.lo, hi=v.hi, level=v.level)


def reasons(unmet: Iterable[Unmet]) -> list[Reason]:
    out = []
    for u in dict.fromkeys(unmet):
        say, steps = _say.unmet(u)
        out.append(
            Reason(
                code=u.code.value,
                say=say,
                next_steps=list(steps),
                reminders=list(_say.reminders(u)),
            )
        )
    return out


def empty_reason(empty: EmptyLedger | None = None) -> Reason:
    kind = ReasonKind.ALL_RETRACTED if isinstance(empty, AllRetracted) else ReasonKind.NO_UPLOADS
    return reasons([Unmet(kind)])[0]


def _flags(est: Estimate) -> list[Flag]:
    return [f.value for f in sorted(est.finding.flags, key=lambda x: x.value)]  # type: ignore[misc]


def estimated(est: Estimate) -> Estimated:
    c = est.finding.commitment
    if c is None:
        raise ValueError(f"estimate {est.estimate_id} makes no forecast")
    return Estimated(
        state="estimated",
        estimate_id=est.estimate_id,
        value=range_of(est.value),
        so_far=c.baselines["naive"],
        resolves_on=c.target.resolves_on,
        flags=_flags(est),
        say=_say.headline(est),
    )


def forecast_claim(est: Estimate) -> ForecastClaim:
    f = est.finding
    return ForecastClaim(
        kind="forecast",
        subject=subject(f.subject.entity),
        metric=f.metric.name.lower(),  # type: ignore[arg-type]
        segment=segment_ref(f.subject.segment),
        number=estimated(est),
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


def decision_view(decision: Decision, as_of: date) -> Envelope[DecisionAnswer]:
    return Envelope[DecisionAnswer](
        contract=CONTRACT_VERSION,
        command="decision",
        as_of=as_of,
        data=DecisionAnswer(**rec(decision.recommendation).model_dump(), outcome=decision.outcome),
    )


def issues(quality: QualityReport) -> list[Issue]:
    return [
        Issue(
            code=i.code.value,  # type: ignore[arg-type]
            severity=i.severity.value,  # type: ignore[arg-type]
            count=i.count,
            detail=i.detail,
            overridable=i.overridable,
        )
        for i in quality.issues
    ]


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
            unmet = [u for c in report.capabilities if c.analysis == analysis for u in c.unmet]
            if unmet:
                groups.append(
                    UnavailableGroup(
                        kind="unavailable",
                        analysis=ref,
                        title=title,
                        reasons=reasons(unmet),
                    )
                )
    return Envelope[RunPayload](
        contract=CONTRACT_VERSION,
        command="run",
        as_of=report.as_of,
        data=RunPayload(
            quality=issues(report.quality),
            totals=[forecast_claim(e) for e in totals],
            groups=groups,
            recommendations=[rec(r) for r in report.recommendations],
            newly_logged=report.newly_logged,
        ),
    )


def explain_view(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Envelope[ExplainPayload]:
    ensure_schema(con)
    est = _ledger.get_estimate(con, estimate_id)
    ids = est.finding.evidence.upload_ids
    quality = _ledger.upload_quality(con, ids)
    logged = _ledger.uploads_named(con, ids)
    sources = [upload_row(logged[i]) for i in ids if i in logged]
    return Envelope[ExplainPayload](
        contract=CONTRACT_VERSION,
        command="explain",
        as_of=est.as_of,
        data=_say.explanation_of(est, quality.issues, sources),
    )


def upload_row(u: _ledger.LoggedUpload) -> UploadRow:
    return UploadRow(
        upload_id=u.upload_id,
        file=u.file,
        platform=u.platform,
        breakdown=list(u.breakdown.dims),
        known_at=u.known_at,
        rows=u.rows,
        state=u.state,
    )


def uploads_view(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[UploadsPayload]:
    ensure_schema(con)
    try:
        latest = _ledger.latest_upload_day(con)
    except AllRetracted as every:
        latest = every.since
    return Envelope[UploadsPayload](
        contract=CONTRACT_VERSION,
        command="uploads",
        as_of=as_of or latest,
        data=UploadsPayload(
            uploads=[upload_row(u) for u in _ledger.upload_rows(con, known_by=as_of)]
        ),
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
        availability = (
            Supported(state="supported")
            if cap.supported
            else Unavailable(state="unavailable", reasons=reasons(cap.unmet))
        )
        rows.append(
            CapabilityRow(
                analysis=ref, title=cap.analysis.title, scope=scope, availability=availability
            )
        )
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


def _side(est: Estimate) -> PickSide:
    return PickSide(estimate_id=est.estimate_id, segment=segment_ref(est.finding.subject.segment))


def _pick(p: EnginePick) -> Pick:
    lo, hi = p.effect_range
    spend = p.metric is Metric.CPA
    return Pick(
        recommendation_id=p.recommendation.recommendation_id,
        verdict=p.recommendation.verdict,
        say=Say(code="rec.favour", text=p.recommendation.action),
        favoured=_side(p.favoured),
        other=_side(p.other),
        volume=Volume(
            amount=p.volume,
            unit="spend" if spend else (p.other.finding.metric.denominator or "impressions"),
        ),
        effect=Effect(
            metric=_say.gained(p.metric),  # type: ignore[arg-type]
            range=Range(point=p.effect, lo=lo, hi=hi, level=0.8),
            say=_say.effect(p),
        ),
        confidence=Confidence(value=p.confidence, say=_say.confidence(p)),
    )


def _settled(p: EnginePick, est: Estimate, actual: float | None) -> Settled:
    if actual is None:
        raise ValueError(f"follow-up of {p.recommendation.recommendation_id} is not resolved")
    return Settled(
        state="settled",
        estimate_id=est.estimate_id,
        actual=actual,
        resolved_on=p.resolves_on,
        in_range=est.value.contains(actual),
        say=_say.settled(est, actual, p.metric),
    )


def _follow_up(u: EngineFollowUp) -> FollowUp:
    p = u.pick
    return FollowUp(
        recommendation_id=p.recommendation.recommendation_id,
        say=_say.followup(u),
        favoured=_settled(p, p.favoured, u.favoured_actual),
        other=_settled(p, p.other, u.other_actual),
        held=(u.effect_actual or 0.0) > 0,
    )


def brief_view(b: Brief) -> Envelope[BriefPayload]:
    return Envelope[BriefPayload](
        contract=CONTRACT_VERSION,
        command="brief",
        as_of=b.as_of,
        data=BriefPayload(
            items=[_pick(p) for p in b.items],
            held_back=b.held_back,
            notes=_say.brief_notes(b),
            follow_ups=[_follow_up(u) for u in b.follow_ups[: b.limit]],
            decided=[_pick(p) for p in b.decided],
        ),
    )


def _window(span: tuple[date, date]) -> Window:
    return Window(start=span[0], end=span[1])


def _change(c: engine_change.Change) -> Change:
    est = c.estimate
    f = est.finding
    steps = {s.code: s.values for s in f.evidence.steps}
    base = {
        "estimate_id": est.estimate_id,
        "subject": subject(f.subject.entity),
        "totals": ChangeTotals(
            cur=float(steps["change.total"]["cur"]),
            prev=float(steps["change.total"]["prev"]),
            seen=float(steps["change.total"]["seen"]),
            range=range_of(est.value),
        ),
        "noise": Noise(
            model=steps["change.noise"]["model"],  # type: ignore[arg-type]
            relative_range=float(steps["change.noise"]["range"]),
            z=float(steps["change.noise"]["z"]),
        ),
        "headline": _say.change_headline(f),
        "path": _say.change_path(f),
    }
    if c.call == "shift":
        return ShiftChange(call="shift", **base)  # type: ignore[arg-type]
    if c.call == "steady":
        return SteadyChange(call="steady", **base)  # type: ignore[arg-type]
    check_on = date.fromisoformat(str(steps["change.call"]["check_on"]))
    return TooEarlyChange(call="too_early", check_on=check_on, **base)  # type: ignore[arg-type]


def changes_view(r: ChangeReport) -> Envelope[ChangesPayload]:
    return Envelope[ChangesPayload](
        contract=CONTRACT_VERSION,
        command="changes",
        as_of=r.as_of,
        data=ChangesPayload(
            window=_window(r.window),
            before=_window(r.before),
            total_before=r.total_before,
            total=r.total,
            still_to_arrive=r.still_to_arrive,
            drivers=[Driver(name=n, part=p) for n, p in r.drivers],
            summary=_say.change_summary(r),
            campaigns=[_change(c) for c in r.campaigns],
            unmet=reasons(r.unmet),
        ),
    )


def _row(r: ScorecardRow, by_size: bool) -> TrackRecordRow:
    lo, hi = _say.wilson(r.coverage, r.n)
    return TrackRecordRow(
        analysis=analysis_ref(r.analysis),
        stratum=r.stratum,
        n=r.n,
        in_range=InRange(target=r.nominal, corrected=r.coverage, raw=r.coverage_raw, lo=lo, hi=hi),
        median_error=MedianError(
            corrected=r.median_ape_corrected,
            raw=r.median_ape_raw,
            baselines=dict(r.median_ape_baselines),
        ),
        label=_say.honesty(r.n, (lo, hi), r.nominal),
        say=_say.coverage(r, by_size),
    )


def _table(rows: list[ScorecardRow], by_size: bool) -> Table:
    if not rows:
        return NothingScored(kind="nothing_scored", say=_say.NOTHING_SCORED)
    return Scored(kind="scored", rows=[_row(r, by_size) for r in rows])


def track_record_view(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[TrackRecordPayload]:
    ensure_schema(con)
    day = as_of or _ledger.snapshot(con).as_of
    table = _ledger.score_table(con, as_of=day)
    return Envelope[TrackRecordPayload](
        contract=CONTRACT_VERSION,
        command="track-record",
        as_of=day,
        data=TrackRecordPayload(
            by_made_at=_table(_calibration.scorecard_table(table), False),
            by_size=_table(_calibration.scorecard_table(table, by="size"), True),
        ),
    )


def upload_preview_view(
    prepared: PreparedUpload, *, already_loaded: bool
) -> Envelope[UploadPreview]:
    return Envelope[UploadPreview](
        contract=CONTRACT_VERSION,
        command="upload.preview",
        as_of=prepared.known_at,
        data=UploadPreview(
            upload_id=prepared.upload_id,
            file=prepared.file_name,
            platform=prepared.platform,
            platform_detected=prepared.detected,
            platform_choices=[PlatformChoice(key=k, name=PLATFORM_NAMES[k]) for k in PLATFORMS],
            known_at=prepared.known_at,
            breakdown=list(prepared.breakdown.dims),
            rows=len(prepared.rows),
            first_day=prepared.rows["date"].min(),
            last_day=prepared.rows["date"].max(),
            matched=[MatchedField(field=f, header=h) for f, h in prepared.matched.items()],
            ignored_headers=list(prepared.ignored_headers),
            quality=issues(prepared.quality),
            level=prepared.level.value,  # type: ignore[arg-type]
            blocked=prepared.level is PreviewLevel.BLOCK,
            already_loaded=already_loaded,
            say=_say.upload_preview(prepared, already_loaded),
            next_steps=list(_say.upload_steps(prepared, already_loaded)),
        ),
    )


def upload_written_view(
    upload_id: str, known_at: date, written: int, *, restored: bool = False
) -> Envelope[UploadCommitted]:
    return Envelope[UploadCommitted](
        contract=CONTRACT_VERSION,
        command="upload.commit",
        as_of=known_at,
        data=UploadCommitted(
            upload_id=upload_id,
            rows_written=written,
            already_loaded=written == 0 and not restored,
            restored=restored,
            say=_say.upload_committed(written, restored),
        ),
    )


def upload_committed_view(report: UploadReport) -> Envelope[UploadCommitted]:
    return upload_written_view(
        report.upload_id, report.known_at, report.rows, restored=report.restored
    )


def _figure(claim: ForecastClaim) -> Figure:
    if not isinstance(claim.number, Estimated):
        raise ValueError(f"total {claim.subject.key} is not an estimate")
    return Figure(metric=claim.metric, number=claim.number)


def _unavailable(run: Envelope[RunPayload], analysis: str | None = None) -> list[UnavailableGroup]:
    return [
        g
        for g in run.data.groups
        if isinstance(g, UnavailableGroup) and analysis in (None, g.analysis.name)
    ]


def home_view(run: Envelope[RunPayload], *, limit: int, offset: int) -> Envelope[HomePayload]:
    rows: dict[Subject, list[ForecastClaim]] = {}
    for claim in run.data.totals:
        rows.setdefault(claim.subject, []).append(claim)
    campaigns = [
        CampaignRow(subject=who, figures=[_figure(c) for c in claims])
        for who, claims in rows.items()
    ]
    return Envelope[HomePayload](
        contract=CONTRACT_VERSION,
        command="home",
        as_of=run.as_of,
        data=HomePayload(
            campaigns=campaigns[offset : offset + limit],
            total=len(campaigns),
            waiting=sum(r.verdict == "pending" for r in run.data.recommendations),
            unavailable=_unavailable(run),
        ),
    )


def _current(name: str) -> list[Analysis]:
    return [a for a in ANALYSES if a.key.name == name]


def _entity_of(estimates: list[Estimate]) -> Subject:
    return subject(estimates[0].finding.subject.entity)


def campaign_view(
    run: Envelope[RunPayload], estimates: list[Estimate]
) -> Envelope[CampaignPayload]:
    totals = sorted(
        (e for e in estimates if e.analysis.name == "campaign_total"),
        key=lambda e: e.finding.metric is Metric.CPA,
    )
    horizons = []
    for analysis in _current("delay_forecast"):
        days = sorted(
            (e for e in estimates if e.analysis == analysis.key),
            key=lambda e: e.finding.evidence.date_to,
        )
        if days:
            horizons.append(
                DaysGroup(
                    analysis=analysis_ref(analysis.key),
                    title=analysis.title,
                    days=[
                        DayForecast(day=e.finding.evidence.date_to, number=estimated(e))
                        for e in days
                    ],
                )
            )
    return Envelope[CampaignPayload](
        contract=CONTRACT_VERSION,
        command="campaign",
        as_of=run.as_of,
        data=CampaignPayload(
            subject=_entity_of(estimates),
            figures=[
                Figure(metric=e.finding.metric.name.lower(), number=estimated(e))  # type: ignore[arg-type]
                for e in totals
            ],
            horizons=horizons,
            unavailable=_unavailable(run, "delay_forecast"),
        ),
    )


def _lead(cut: list[Estimate]) -> Lead:
    first = cut[0]
    second = cut[1] if len(cut) > 1 else None
    if second is None:
        return Unclear(state="unclear", why="alone", say=_say.lead_unclear("alone", first, None))
    why = lead_of(first, second)
    if why == "clear":
        (recommendation,) = recommend(cut)
        return Clear(state="clear", rec=rec(recommendation))
    return Unclear(state="unclear", why=why, say=_say.lead_unclear(why, first, second))


def segments_view(
    run: Envelope[RunPayload], estimates: list[Estimate]
) -> Envelope[SegmentsPayload]:
    ranked = sorted(
        (e for e in estimates if e.finding.rank is not None),
        key=lambda e: (entity_key(e), e.finding.rank),
    )
    titles = {str(a.key): a.title for a in ANALYSES}
    order = {str(a.key): i for i, a in enumerate(ANALYSES)}
    cuts = []
    for _, group in groupby(ranked, key=entity_key):
        cut = list(group)
        first = cut[0]
        cuts.append(
            (
                order[str(first.analysis)],
                SegmentCut(
                    analysis=analysis_ref(first.analysis),
                    title=titles[str(first.analysis)],
                    breakdown=first.finding.subject.segment.breakdown.key,
                    metric=first.finding.metric.name.lower(),  # type: ignore[arg-type]
                    ranked=[ranked_claim(e) for e in cut],
                    lead=_lead(cut),
                ),
            )
        )
    return Envelope[SegmentsPayload](
        contract=CONTRACT_VERSION,
        command="segments",
        as_of=run.as_of,
        data=SegmentsPayload(
            subject=_entity_of(estimates),
            cuts=[c for _, c in sorted(cuts, key=lambda t: t[0])],
            unavailable=_unavailable(run, "segment_ranking"),
        ),
    )


def with_verdicts(
    env: Envelope[SegmentsPayload], verdicts: Mapping[str, Verdict]
) -> Envelope[SegmentsPayload]:
    cuts = [
        c.model_copy(
            update={
                "lead": c.lead.model_copy(
                    update={
                        "rec": c.lead.rec.model_copy(
                            update={
                                "verdict": verdicts.get(c.lead.rec.recommendation_id, "pending")
                            }
                        )
                    }
                )
            }
        )
        if isinstance(c.lead, Clear)
        else c
        for c in env.data.cuts
    ]
    return env.model_copy(update={"data": env.data.model_copy(update={"cuts": cuts})})
