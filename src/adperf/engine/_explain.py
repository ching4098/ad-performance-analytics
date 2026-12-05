from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from . import _change_report, _delay, _ledger
from ._changes import ChangeDetection
from ._ledger import ensure_schema
from ._types import Finding, Flag, Metric, Severity
from ._words import _money, _n, _pct, _value

if TYPE_CHECKING:
    import duckdb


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
    **_change_report.STEP_TEMPLATES,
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


def _days(f: Finding) -> str:
    t = f.commitment.target  # type: ignore[union-attr]
    if t.date_from == t.date_to:
        return f"{t.date_from:%d %b}"
    return f"{t.date_from:%d %b} to {t.date_to:%d %b}"


def explain(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Explanation:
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
        headline = _change_report.headline(f)
    elif f.commitment and Flag.FINAL in f.flags:
        what = (
            f"cost per conversion {v.point:,.2f}"
            if f.metric is Metric.CPA
            else f"{v.point:,.0f} conversions"
        )
        headline = f"{who}, {_days(f)}: {what}, final. No late conversions are expected."
    elif f.commitment and f.metric is Metric.CPA and not f.subject.segment.values:
        headline = (
            f"{who}, {_days(f)}: cost per conversion about {v.point:,.2f} once late "
            f"conversions arrive ({level} range {v.lo:,.2f} to {v.hi:,.2f}). "
            f"{f.commitment.baselines['naive']:,.2f} so far."
        )
    elif f.commitment and f.metric.denominator:
        c = f.commitment
        headline = (
            f"For {who}, {seg}: {words} from {c.target.date_from:%d %b} to "
            f"{c.target.date_to:%d %b} about {fmt(v.point)} ({level} range "
            f"{fmt(v.lo)} to {fmt(v.hi)}). {fmt(c.baselines['naive'])} so far."
        )
    elif f.commitment:
        seen = f.commitment.baselines["naive"]
        h = (f.commitment.target.resolves_on - f.commitment.target.date_to).days
        headline = (
            f"{who}, {_days(f)}: about {v.point:,.0f} conversions by day {h} "
            f"({_delay.horizon_name(h)} forecast; {level} range {v.lo:,.0f} to "
            f"{v.hi:,.0f}). {seen:,.0f} so far."
        )
    elif Flag.THIN in f.flags and f.metric.lower_is_better:
        needs = next(s.values["needs"] for s in f.evidence.steps if s.code == "ranking.cost")
        headline = (
            f"For {who}, {seg}: not enough data yet for a {words}. "
            f"{f.evidence.events:,.0f} conversions from {window}; it takes "
            f"{_n(needs)}."
        )
    else:
        headline = (
            f"For {who}, {seg} ranks {f.rank} on {words}: {fmt(v.point)} from "
            f"{window} ({level} range {fmt(v.lo)} to {fmt(v.hi)})."
        )
    because = tuple(STEP_TEMPLATES[s.code](s.values) for s in f.evidence.steps)
    caveats = tuple(FLAG_TEMPLATES[fl] for fl in sorted(f.flags, key=lambda x: x.value))
    quality = _ledger.upload_quality(con, f.evidence.upload_ids)
    caveats += tuple(i.detail for i in quality.issues if i.severity is Severity.WARN)
    cal = est.calibration
    record = None
    if f.commitment and cal.n_scored:
        record = (
            f"of {cal.n_scored} earlier forecasts made at {f.commitment.stratum}, "
            f"{cal.coverage_before or 0:.0%} landed inside their range. This one was "
            f"scaled by {cal.bias:.2f} and its range widened x{cal.widen:.2f}."
        )
    return Explanation(headline, because, caveats, record)
