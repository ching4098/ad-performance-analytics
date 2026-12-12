from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import date, timedelta
from statistics import NormalDist
from typing import TYPE_CHECKING

from adperf.contract.types import (
    Calibrated,
    Calibration,
    ExplainPayload,
    Honesty,
    NextStep,
    NoRecord,
    Reminder,
    Say,
    UploadRow,
)

from . import _delay
from ._changes import LEVEL, ChangeDetection, _date
from ._types import (
    ALL_RETRACTED_TEXT,
    NO_UPLOADS_TEXT,
    Estimate,
    Finding,
    Flag,
    Issue,
    Metric,
    PreviewLevel,
    Reason,
    ScorecardRow,
    Severity,
    Unmet,
)
from ._words import _money, _n, _pct, _value

if TYPE_CHECKING:
    from ._brief import Brief, FollowUp, Pick
    from ._change_report import ChangeReport
    from ._ingest import PreparedUpload

CHANGE_STEP_TEMPLATES = {
    "change.total": lambda v: (
        f"Conversions by day {v['horizon']} after delivery: {float(v['cur']):,.0f} from "
        f"{_date(v['cur_from']):%d %b} to {_date(v['cur_to']):%d %b} against "
        f"{float(v['prev']):,.0f} from {_date(v['prev_from']):%d %b}; clicks went from "
        f"{float(v['clicks_prev']):,.0f} to {float(v['clicks_cur']):,.0f}."
        + (
            f" {float(v['seen']):,.0f} have arrived; the rest is the delay forecast "
            f"(80% range {float(v['lo']):,.0f} to {float(v['hi']):,.0f})."
            if float(v["cur"]) - float(v["seen"]) >= 0.5
            else ""
        )
    ),
    "change.noise": lambda v: (
        f"For a campaign of this size, {LEVEL:.0%} of changes between "
        + ("adjacent windows" if v["model"] == "week" else "windows of steady days")
        + f" fall within ±{float(v['range']):.0%}"
        + (
            f" (learned from {int(v['pairs']):,} matured window pairs)."
            if v["model"] == "week"
            else " (learned from how much days scatter within a window)."
        )
        + f" This change is {abs(float(v['z'])):.1f} times its usual spread."
    ),
    "change.call": lambda v: {
        "shift": "That is outside normal variation: a real shift.",
        "steady": "That is within normal variation.",
        "too_early": (
            f"Late conversions still to come could put it on either side; the "
            f"window matures on {_date(v['check_on']):%d %b}."
        ),
    }[str(v["call"])],
    "change.day": lambda v: (
        f"The day that moved most: {_date(v['day']):%a %d %b}, {float(v['prev']):,.0f} to "
        f"{float(v['cur']):,.0f} against the same weekday before ({float(v['part']):+,.0f} "
        f"beyond noise; the campaign moved {float(v['of']):+,.0f} in all)."
    ),
    "change.segment": lambda v: (
        f"By {v['breakdown']}, it came mostly from {v['segment']}: {float(v['prev']):,.0f} "
        f"to {float(v['cur']):,.0f} ({float(v['part']):+,.0f} beyond noise; the campaign "
        f"moved {float(v['of']):+,.0f} in all)."
    ),
    "change.next": lambda v: (
        f"Next {v['days']} days: "
        + (
            f"this window's level, moved as the same weeks moved a year earlier "
            f"({float(v['last_year_before']):,.0f} to {float(v['last_year']):,.0f})."
            if "last_year" in v
            else "a real shift should hold at the new level."
            if v["call"] == "shift"
            else "about this window's level."
        )
        + " This forecast is scored when they mature."
    ),
}


STEP_TEMPLATES = {
    "delay.seen": lambda v: (
        f"{_n(v['seen'])} conversions had arrived {v['age']} day(s) after delivery."
        if float(v["seen"])
        else f"No conversion has arrived yet, {v['age']} day(s) after delivery."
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
    "delay.forecast": lambda v: (
        f"Weighing the two: {float(v['point']):,.1f} conversions by day {v['horizon']}."
    ),
    "delay.cost": lambda v: (
        f"At that count the day's cost per conversion is {float(v['cpa_forecast']):,.2f}, not "
        f"the {float(v['cpa_now']):,.2f} it shows today."
        if v.get("cpa_now") is not None
        else f"At that count the day's cost per conversion would be "
        f"{float(v['cpa_forecast']):,.2f}. Today it cannot be computed."
    ),
    "delay.final": lambda v: (
        f"The same dates, uploaded again at least {v['age']} days after delivery, did not "
        f"change ({_n(v['compared'])} conversions compared). These numbers are final, so no "
        "late conversions are expected."
    ),
    "total.final": lambda v: (
        f"{v['days']} recent day(s), all from a source whose numbers are final: "
        f"{_n(v['seen'])} conversions, with none still to arrive."
    ),
    "total.final_cost": lambda v: (
        f"{float(v['spend']):,.2f} was spent over these days: {float(v['cpa']):,.2f} per "
        "conversion, final."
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
        "its own."
        if float(v["rho"]) > 0
        else "Matured days show no tendency to miss in the same direction, so the days' ranges "
        "are combined as independent."
    ),
    "total.cost": lambda v: (
        f"{float(v['spend']):,.2f} was spent over these days: {float(v['cpa_forecast']):,.2f} "
        f"per conversion once late ones arrive, not the {float(v['cpa_now']):,.2f} it shows "
        "today."
    ),
    "ranking.cell": lambda v: (
        f"{_n(v['n'])} {v['num']} from {_n(v['d'])} {v['den']} in this cell ({_pct(v['rate'])})."
    ),
    "ranking.cost": lambda v: (
        f"{_n(v['conversions'])} conversions from {_money(v['spend'])} of spend in this cell"
        + (
            f" ({_money(float(v['spend']) / float(v['conversions']))} each)."
            if float(v["conversions"])
            else "."
        )
    ),
    "ranking.pooled": lambda v: (
        f"Its overall rate and the segment's overall rate predict {_pct(v['expected'])} "
        f"here (a prior worth {_n(v['k'])} {v.get('den', 'trials')})."
    ),
    "ranking.cost_pooled": lambda v: (
        f"The campaign's overall cost per conversion and the segment's predict "
        f"{_money(v['expected'])} here (a prior worth {_money(v['k'])} of spend)."
    ),
    "ranking.shrunk": lambda v: (
        f"The estimate puts {float(v['weight']):.0%} of its weight on the cell's own data."
    ),
    "ranking.matured": lambda v: (
        f"Recent days are still missing late conversions, so their {v['den']} count as "
        f"{_n(v['effective'])} in all: the share that has usually converted by that age."
    ),
    "ranking.drift": lambda v: (
        f"Rates in this breakdown move by about {float(v['relative_sd']):.0%} from one period "
        "to the next beyond chance, so the range for next week allows for that."
        + (
            f" Counts here vary {float(v['dispersion']):.1f} times as much as independent "
            "trials would, and the range allows for that too."
            if float(v.get("dispersion", 1.0)) > 1.0
            else ""
        )
    ),
    "ranking.forecast": lambda v: (
        f"Over the next {v['days']} days, at about {_n(v.get('exposure', v['trials']))} "
        f"{v['den']}, it should land in the range given."
    ),
    **CHANGE_STEP_TEMPLATES,
}


FLAG_TEMPLATES = {
    Flag.THIN: "Little data in this cell; the estimate is mostly the pooled answer.",
    Flag.IMMATURE: "Recent days are still missing late conversions.",
    Flag.FINAL: "These numbers are final, so there is nothing to forecast.",
    Flag.UNCALIBRATED: "No earlier forecast of this kind has been scored yet.",
    Flag.NO_OWN_CURVE: "This campaign has no matured history; the pooled delay curve was used.",
    Flag.NO_SEASON_PRECEDENT: (
        "These weeks fall in the holiday season and this campaign has no data for the same "
        "weeks a year earlier, so the forecast cannot know the season's turns."
    ),
}


def change_pct(prev: float, cur: float) -> str:
    if prev == 0:
        return "new"
    x = cur / prev - 1
    return "no change" if abs(x) < 0.005 else f"{x:+.0%}"


def change_headline(finding: Finding) -> Say:
    v = {s.code: s.values for s in finding.evidence.steps}
    t, noise, call = v["change.total"], v["change.noise"], v["change.call"]
    who = finding.subject.entity.label()
    prev, cur = float(t["prev"]), float(t["cur"])
    days = (_date(t["cur_to"]) - _date(t["cur_from"])).days + 1
    if finding.commitment:
        c = finding.commitment
        why = (
            "if last year's move over the same weeks repeats"
            if "last_year" in v.get("change.next", {})
            else "if the shift holds"
            if call["call"] == "shift"
            else "if the level holds"
        )
        return Say(
            code="headline.change.forecast",
            text=(
                f"{who}, {c.target.date_from:%d %b} to {c.target.date_to:%d %b}: about "
                f"{finding.value.point:,.0f} conversions by day {t['horizon']} {why} "
                f"(80% range {finding.value.lo:,.0f} to {finding.value.hi:,.0f})."
            ),
        )
    late = cur - float(t["seen"])
    head = (
        f"{who}, {_date(t['cur_from']):%d %b} to {_date(t['cur_to']):%d %b}: "
        f"{cur:,.0f} conversions by day {t['horizon']} against {prev:,.0f} in the {days} "
        f"days before ({change_pct(prev, cur)})"
    )
    head += f", {late:,.0f} of them still to arrive. " if late >= 0.5 else ". "
    rng = f"±{float(noise['range']):.0%}"
    kind = str(call["call"])
    tail = {
        "shift": f"A real shift: normal variation is {rng}.",
        "steady": f"Within normal variation ({rng}).",
        "too_early": (
            f"Too early to tell: late conversions could still decide it. Check again "
            f"on {_date(call['check_on']):%d %b}."
        ),
    }[kind]
    return Say(code=f"headline.change.{kind}", text=head + tail)


def _days(f: Finding) -> str:
    t = f.commitment.target  # type: ignore[union-attr]
    if t.date_from == t.date_to:
        return f"{t.date_from:%d %b}"
    return f"{t.date_from:%d %b} to {t.date_to:%d %b}"


def headline(est: Estimate) -> Say:
    f, v = est.finding, est.value
    who, seg = f.subject.entity.label(), f.subject.segment.label()
    level = f"{v.level:.0%}"
    words = f.metric.words

    def fmt(x: float) -> str:
        return _value(f.metric, x)

    window = f"{f.evidence.date_from:%d %b} to {f.evidence.date_to:%d %b}"
    if est.analysis.name == ChangeDetection().key.name:
        return change_headline(f)
    if f.commitment and Flag.FINAL in f.flags:
        what = (
            f"cost per conversion {v.point:,.2f}"
            if f.metric is Metric.CPA
            else f"{v.point:,.0f} conversions"
        )
        return Say(
            code="headline.final",
            text=f"{who}, {_days(f)}: {what}, final. No late conversions are expected.",
        )
    if f.commitment and f.metric is Metric.CPA and not f.subject.segment.values:
        return Say(
            code="headline.total.cpa",
            text=(
                f"{who}, {_days(f)}: cost per conversion about {v.point:,.2f} once late "
                f"conversions arrive ({level} range {v.lo:,.2f} to {v.hi:,.2f}). "
                f"{f.commitment.baselines['naive']:,.2f} so far."
            ),
        )
    if f.commitment and f.metric.denominator:
        c = f.commitment
        return Say(
            code="headline.segment.forecast",
            text=(
                f"For {who}, {seg}: {words} from {c.target.date_from:%d %b} to "
                f"{c.target.date_to:%d %b} about {fmt(v.point)} ({level} range "
                f"{fmt(v.lo)} to {fmt(v.hi)}). {fmt(c.baselines['naive'])} so far."
            ),
        )
    if f.commitment:
        seen = f.commitment.baselines["naive"]
        h = (f.commitment.target.resolves_on - f.commitment.target.date_to).days
        return Say(
            code="headline.total.conversions",
            text=(
                f"{who}, {_days(f)}: about {v.point:,.0f} conversions by day {h} "
                f"({_delay.horizon_name(h)} forecast; {level} range {v.lo:,.0f} to "
                f"{v.hi:,.0f}). {seen:,.0f} so far."
            ),
        )
    if Flag.THIN in f.flags and f.metric.lower_is_better:
        needs = next(s.values["needs"] for s in f.evidence.steps if s.code == "ranking.cost")
        return Say(
            code="headline.ranking.thin",
            text=(
                f"For {who}, {seg}: not enough data yet for a {words}. "
                f"{f.evidence.events:,.0f} conversions from {window}; it takes "
                f"{_n(needs)}."
            ),
        )
    return Say(
        code="headline.ranking",
        text=(
            f"For {who}, {seg} ranks {f.rank} on {words}: {fmt(v.point)} from "
            f"{window} ({level} range {fmt(v.lo)} to {fmt(v.hi)})."
        ),
    )


def record(est: Estimate) -> Calibrated | NoRecord:
    cal, c = est.calibration, est.finding.commitment
    if not (c and cal.n_scored):
        return NoRecord(state="none")
    if cal.coverage_before is None:
        raise ValueError(f"estimate {est.estimate_id} was calibrated without a coverage")
    text = (
        f"of {cal.n_scored} earlier forecasts made at {c.stratum}, "
        f"{cal.coverage_before:.0%} landed inside their range. This one was "
        f"scaled by {cal.bias:.2f} and its range widened x{cal.widen:.2f}."
    )
    return Calibrated(
        state="calibrated",
        say=Say(code="record.calibrated", text=text),
        calibration=Calibration(
            n_scored=cal.n_scored,
            coverage_before=cal.coverage_before,
            bias=cal.bias,
            widen=cal.widen,
        ),
    )


def explanation_of(
    est: Estimate, upload_issues: Iterable[Issue], sources: list[UploadRow]
) -> ExplainPayload:
    f = est.finding
    because = [
        Say(code=f"step.{s.code}", text=STEP_TEMPLATES[s.code](s.values)) for s in f.evidence.steps
    ]
    caveats = [
        Say(code=f"flag.{fl.value}", text=FLAG_TEMPLATES[fl])
        for fl in sorted(f.flags, key=lambda x: x.value)
    ]
    caveats += [
        Say(code=f"quality.{i.code.value}", text=i.detail)
        for i in upload_issues
        if i.severity is Severity.WARN
    ]
    return ExplainPayload(
        estimate_id=est.estimate_id,
        headline=headline(est),
        because=because,
        caveats=caveats,
        track_record=record(est),
        uploads=list(f.evidence.upload_ids),
        sources=sources,
    )


def _upload(label: str, *flags: str) -> NextStep:
    return NextStep(label=label, command=" ".join(["adperf ingest upload FILE", *flags]))


def unmet(u: Unmet) -> tuple[Say, tuple[NextStep, ...]]:
    v = u.values
    steps: tuple[NextStep, ...] = ()
    match u.code:
        case Reason.NO_CUT:
            key = str(v["breakdown"])
            what = f"broken down by {key}" if key else "with totals"
            text = f"No export {what} has been uploaded."
            dims = [f"--dimension {d}=Header" for d in key.split("+") if d]
            steps = (_upload(f"Upload an export {what}", *dims),)
        case Reason.MISSING_COLUMN:
            key = str(v.get("breakdown", ""))
            where = f"The export broken down by {key}" if key else "The export"
            text = f"{where} has no {v['columns']} column."
        case Reason.NEEDS_SEGMENT:
            text = (
                "Upload an export broken down by a segment (device, age, placement, ...); "
                "map the column with --dimension name=Header if it is not recognised."
            )
            steps = (
                _upload("Upload an export broken down by a segment", "--dimension name=Header"),
            )
        case Reason.TOO_FEW_SEGMENTS:
            text = f"Only {v['have']} segment(s) in the export; at least {v['need']} are needed."
        case Reason.TOO_FEW_EVENTS:
            text = (
                f"Only {float(v['have']):,.0f} {v['column']} so far; "
                f"at least {float(v['need']):,.0f} are needed."
            )
        case Reason.TOO_FEW_DAYS:
            text = (
                f"Needs {v['need']} days of data to compare two windows; "
                f"the uploads cover {v['have']}."
            )
        case Reason.SINGLE_UPLOAD:
            text = (
                "Every date has been uploaded once, so the engine cannot tell whether late "
                "conversions are still arriving or the numbers are already final. Upload the "
                f"same dates again {v['horizon']} or more days after delivery, holding "
                f"{float(v['min_conversions']):,.0f}+ conversions in all: if they have not "
                "changed, the engine reports the numbers as final; if they grew, it forecasts "
                "the late ones."
            )
            steps = _again(v)
        case Reason.NEEDS_RESTATED_HISTORY:
            text = (
                f"Needs the same dates uploaded again {v['horizon']} or more days after "
                f"delivery, holding {float(v['min_conversions']):,.0f}+ conversions in all; the "
                "engine learns how late conversions arrive from what changed."
            )
            steps = _again(v)
        case Reason.NO_UPLOADS:
            text = NO_UPLOADS_TEXT
            steps = (_upload("Choose an export"),)
        case Reason.ALL_RETRACTED:
            text = ALL_RETRACTED_TEXT
            steps = (_upload("Choose an export"),)
        case Reason.METRIC_SUBSTITUTED:
            chosen = Metric[str(v["chosen"]).upper()]
            has = "has" if chosen is Metric.CTR else "has no"
            text = f"Segments are ranked by {chosen.words} instead: the export {has} impressions."
    return Say(code=f"unmet.{u.code.value}", text=text), steps


def reminders(u: Unmet) -> tuple[Reminder, ...]:
    v = u.values
    if u.code not in (Reason.SINGLE_UPLOAD, Reason.NEEDS_RESTATED_HISTORY) or not v["after"]:
        return ()
    on = _date(v["after"])
    horizon = int(v["horizon"])
    last = on - timedelta(days=horizon)
    return (
        Reminder(
            on=on,
            say=Say(
                code=f"remind.{u.code.value}",
                text=(
                    f"Deliveries up to {last:%d %b} are now {horizon} days old. Upload those "
                    "dates again so the engine can learn how late conversions arrive."
                ),
            ),
        ),
    )


def _again(v: dict[str, float | int | str]) -> tuple[NextStep, ...]:
    after = str(v["after"])
    if not after:
        return (_upload("Upload the same dates again"),)
    return (_upload(f"Upload the same dates again on or after {after}", f"--known-at {after}"),)


def favour(first: Estimate, second: Estimate) -> Say:
    metric = first.finding.metric
    who = first.finding.subject.entity.label()
    a, b = (e.finding.subject.segment.label() for e in (first, second))
    return Say(
        code="rec.favour",
        text=(
            f'For "{who}", favour {a} over {b} ({metric.words} '
            f"{_value(metric, first.value.point)} vs {_value(metric, second.value.point)})."
        ),
    )


def lead_unclear(why: str, first: Estimate, second: Estimate | None) -> Say:
    metric = first.finding.metric
    who = first.finding.subject.entity.label()
    a = first.finding.subject.segment.label()
    if second is None:
        text = (
            f'For "{who}", only {a} was ranked on {metric.words}, so there is nothing to compare.'
        )
    else:
        b = second.finding.subject.segment.label()
        if why == "thin":
            text = (
                f'For "{who}", there is too little data to call {metric.words} between {a} and {b}.'
            )
        else:
            text = (
                f'For "{who}", {a} and {b} are too close to call on {metric.words} '
                f"({_value(metric, first.value.point)} vs {_value(metric, second.value.point)})."
            )
    return Say(code=f"lead.{why}", text=text)


def gained(m: Metric) -> str:
    return "conversions" if m is Metric.CPA else m.numerator


def effect(p: Pick) -> Say:
    den = p.other.finding.metric.denominator or "impressions"
    volume = f"{_money(p.volume)} of spend" if p.metric is Metric.CPA else f"{_n(p.volume)} {den}"
    lo, hi = p.effect_range
    return Say(
        code="brief.effect",
        text=(
            f"Next week {p.other.finding.subject.segment.label()} should get about {volume}; "
            f"at {p.favoured.finding.subject.segment.label()}'s rate that would bring about "
            f"{p.effect:,.0f} more {gained(p.metric)} (80% range {lo:,.0f} to {hi:,.0f})."
        ),
    )


def confidence(p: Pick) -> Say:
    if p.confidence > 0.95:
        return Say(code="brief.confidence.over_95", text="Chance it holds: over 95%.")
    return Say(code="brief.confidence.pct", text=f"Chance it holds: {p.confidence:.0%}.")


def settled(est: Estimate, actual: float, metric: Metric) -> Say:
    return Say(
        code="brief.settled",
        text=f"{est.finding.subject.segment.label()} came out at {_value(metric, actual)}.",
    )


def followup(u: FollowUp) -> Say:
    p, m = u.pick, u.pick.metric
    a, o = (e.finding.subject.segment.label() for e in (p.favoured, p.other))
    t = p.favoured.finding.commitment.target  # type: ignore[union-attr]
    gain = u.effect_actual or 0.0
    who = p.favoured.finding.subject.entity.label()
    verdict = (
        f"It held: the move would have brought about {gain:,.0f} more {gained(m)}"
        if gain > 0
        else f"It did not hold: the move would have lost about {-gain:,.0f} {gained(m)}"
    )
    return Say(
        code="brief.followup.held" if gain > 0 else "brief.followup.did_not_hold",
        text=(
            f'Follow-up on {p.recommendation.recommendation_id} (approved): for "{who}" '
            f"from {t.date_from:%d %b} to {t.date_to:%d %b} it expected {a} at "
            f"{_value(m, p.favoured.value.point)} and {o} at "
            f"{_value(m, p.other.value.point)}. They came out at "
            f"{_value(m, u.favoured_actual)} and {_value(m, u.other_actual)}. "  # type: ignore[arg-type]
            f"{verdict}, against {p.effect:,.0f} more expected."
        ),
    )


def brief_notes(b: Brief) -> list[Say]:
    notes = []
    if not b.items:
        notes.append(Say(code="brief.idle", text="Nothing to decide today."))
    if b.held_back:
        notes.append(
            Say(
                code="brief.held_back",
                text=f"{b.held_back} more recommendation(s) held back; `adperf run` lists all.",
            )
        )
    if len(b.follow_ups) > b.limit:
        held = sum((u.effect_actual or 0.0) > 0 for u in b.follow_ups)
        notes.append(
            Say(
                code="brief.followups_trimmed",
                text=(
                    f"{len(b.follow_ups)} approved recommendation(s) were scored in the last "
                    f"7 days and {held} held. Showing {b.limit}: any that did not hold first, "
                    "then the latest."
                ),
            )
        )
    return notes


def change_path(finding: Finding) -> list[Say]:
    return [
        Say(code=f"step.{s.code}", text=STEP_TEMPLATES[s.code](s.values))
        for s in finding.evidence.steps
        if s.code in ("change.day", "change.segment")
    ]


def change_summary(r: ChangeReport) -> list[Say]:
    if not r.campaigns:
        return [Say(code="change.summary.none", text="no change to report")]
    (a, b), (c, d) = r.window, r.before
    late = (
        f", {r.still_to_arrive:,.0f} of them still to arrive." if r.still_to_arrive >= 0.5 else "."
    )
    lines = [
        Say(
            code="change.summary.window",
            text=(
                f"as of {r.as_of}: {a:%d %b} to {b:%d %b} against {c:%d %b} to {d:%d %b}, "
                "conversions by day 7 after delivery"
            ),
        ),
        Say(
            code="change.summary.total",
            text=(
                f"All campaigns: {r.total:,.0f} against {r.total_before:,.0f} "
                f"({change_pct(r.total_before, r.total)})" + late
            ),
        ),
    ]
    if r.drivers:
        top = ", ".join(f"{name} ({part:+,.0f})" for name, part in r.drivers[:3])
        lines.append(
            Say(code="change.summary.drivers", text=f"Most of the change came from {top}.")
        )
    else:
        lines.append(
            Say(
                code="change.summary.no_drivers",
                text="No campaign moved it beyond normal variation.",
            )
        )
    count = {k: sum(c.call == k for c in r.campaigns) for k in ("shift", "too_early", "steady")}
    lines.append(
        Say(
            code="change.summary.counts",
            text=(
                f"{count['shift']} real shift(s), {count['too_early']} too early to "
                f"tell, {count['steady']} within normal variation."
            ),
        )
    )
    return lines


WILSON_Z = NormalDist().inv_cdf(0.975)
JUDGEABLE_WIDTH = 0.20


def wilson(share: float, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    z2 = WILSON_Z**2
    centre = (share + z2 / (2 * n)) / (1 + z2 / n)
    half = WILSON_Z * math.sqrt(share * (1 - share) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return centre - half, centre + half


def honesty(n: int, interval: tuple[float, float], target: float) -> Honesty:
    lo, hi = interval
    if hi - lo > JUDGEABLE_WIDTH:
        return Honesty(
            code="too_few_to_judge",
            say=Say(
                code="record.too_few_to_judge",
                text=f"Too few scored forecasts to judge: {n:,} so far.",
            ),
        )
    if lo <= target <= hi:
        return Honesty(
            code="about_right",
            say=Say(
                code="record.about_right",
                text=f"The ranges are about right: they hold the {target:.0%} they aim for.",
            ),
        )
    if lo > target:
        return Honesty(
            code="too_wide",
            say=Say(
                code="record.too_wide",
                text=f"The ranges are too wide: more landed inside than the {target:.0%} aimed at.",
            ),
        )
    return Honesty(
        code="too_narrow",
        say=Say(
            code="record.too_narrow",
            text=f"The ranges are too narrow: fewer landed inside than the {target:.0%} aimed at.",
        ),
    )


def coverage(row: ScorecardRow, by_size: bool) -> Say:
    what = f"of size {row.stratum}" if by_size else f"made at {row.stratum}"
    return Say(
        code="record.coverage_size" if by_size else "record.coverage",
        text=(
            f"Of {row.n:,} forecasts {what}, {row.coverage:.0%} landed in range "
            f"(aim {row.nominal:.0%})."
        ),
    )


NOTHING_SCORED = Say(code="record.none", text="no forecast has been scored yet")


def upload_preview(p: PreparedUpload, already_loaded: bool) -> Say:
    first, last = p.rows["date"].min(), p.rows["date"].max()
    if p.level is PreviewLevel.BLOCK:
        return Say(code="upload.blocked", text="Nothing is written. The file has a problem to fix.")
    if already_loaded:
        return Say(
            code="upload.already", text="This file is already loaded. Nothing would be written."
        )
    return Say(
        code="upload.preview",
        text=f"{len(p.rows):,} rows from {first} to {last} would be written.",
    )


def upload_steps(p: PreparedUpload, already_loaded: bool) -> tuple[NextStep, ...]:
    if p.level is PreviewLevel.BLOCK or already_loaded:
        return ()
    flags = ["--platform", p.platform, "--known-at", p.known_at.isoformat()]
    flags += [f'--dimension {d}="{p.matched[d]}"' for d in p.breakdown.dims if d in p.matched]
    return (_upload("Write these rows", *flags, "--yes"),)


def upload_committed(written: int, restored: bool = False) -> Say:
    if restored:
        return Say(
            code="upload.restored",
            text="Restored the retracted upload; its rows were already in the ledger.",
        )
    if written == 0:
        return Say(code="upload.skipped", text="skipped (already loaded)")
    return Say(code="upload.committed", text=f"Wrote {written:,} rows.")


def no_campaign_data(campaign: str, as_of: date | None) -> str:
    day = f" as of {as_of}" if as_of else ""
    return f"no campaign {campaign!r} has data{day}"
