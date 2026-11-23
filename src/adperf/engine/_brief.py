"""The brief: a day's recommendations as predictions about next week, ranked and capped.

A recommendation compares two segments' rates over the last window. Each segment also has a
forecast for next week (SegmentRanking logs both), so a recommendation carries a prediction:
next week the favoured segment's rate should beat the other's by about the forecast gap.
That prediction is what the brief ranks on and what follow-up scores. Nothing here is stored.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from ._types import Estimate, Interval, Metric, Recommendation

#: z of the 90th percentile: an 80% central range spans 2 * Z80 standard deviations
Z80 = 1.2815515655446004


def _rate(metric: Metric, x: float) -> float:
    """Events per unit of exposure. Cost per conversion is spend per event, so inverted."""
    return 1.0 / x if metric is Metric.CPA else x


def _sd(metric: Metric, iv: Interval) -> float:
    lo, hi = sorted((_rate(metric, iv.lo), _rate(metric, iv.hi)))
    return (hi - lo) / (2 * Z80)


@dataclass(frozen=True)
class Pick:
    """One recommendation as a prediction about the week after `as_of`.

    `favoured` and `other` are the two segments' next-week forecasts (calibrated), and
    `volume` is the other segment's expected exposure next week (impressions, clicks or
    spend), the amount a person could move.
    """

    recommendation: Recommendation
    as_of: date
    metric: Metric
    favoured: Estimate
    other: Estimate
    volume: float

    @property
    def resolves_on(self) -> date:
        """The day the week it predicts can be scored."""
        return self.favoured.finding.commitment.target.resolves_on  # type: ignore[union-attr]

    @property
    def gap(self) -> float:
        """Expected events per unit of exposure gained by the move (positive = better)."""
        m = self.metric
        return _rate(m, self.favoured.value.point) - _rate(m, self.other.value.point)

    @property
    def gap_sd(self) -> float:
        m = self.metric
        return math.hypot(_sd(m, self.favoured.value), _sd(m, self.other.value))

    @property
    def effect(self) -> float:
        """Extra events (clicks or conversions) next week if the other's volume moved."""
        return self.gap * self.volume

    @property
    def effect_range(self) -> tuple[float, float]:
        """80% range of the effect, from the two forecasts' ranges taken as independent."""
        half = Z80 * self.gap_sd * self.volume
        return self.effect - half, self.effect + half

    @property
    def confidence(self) -> float:
        """Chance, from the two next-week ranges, that the favoured segment does better."""
        if self.gap_sd == 0:
            return 1.0 if self.gap > 0 else 0.0
        return 0.5 * (1 + math.erf(self.gap / self.gap_sd / math.sqrt(2)))

    @property
    def rank_key(self) -> tuple[float, float]:
        """What the brief orders by, largest first: the low end of the effect's 80% range,
        for picks whose range clears zero, then the rest by confidence.

        On the Criteo replay this put the favoured segment ahead the next week 97% of the
        time in the top five (86% for all picks), against 89% for ordering by expected
        effect alone. Ordering by the low end alone failed on GA4, where no range cleared
        zero and it put the smallest picks first (docs/findings/2026-11-brief-and-follow-up.md).
        """
        lo = self.effect_range[0]
        return (max(lo, 0.0), self.gap / self.gap_sd if self.gap_sd else math.inf)

    @property
    def advice(self) -> tuple[object, ...]:
        """The same advice on another day: campaign, favoured segment, other segment."""
        f, o = self.favoured.finding, self.other.finding
        return (str(self.favoured.analysis), f.subject.entity, f.subject.segment,
                o.subject.segment)


def picks(estimates: list[Estimate], recs: list[Recommendation]) -> list[Pick]:
    """Pair each recommendation with the next-week forecasts of its two segments.

    A recommendation whose segments have no forecast (no volume expected next week) has
    nothing to predict and is left out."""
    by_id = {e.estimate_id: e for e in estimates}
    forecast = {
        (e.analysis, e.finding.subject, e.finding.metric): e
        for e in estimates if e.is_prediction and e.finding.subject.segment.values
    }
    out = []
    for rec in recs:
        first, second = (by_id[i] for i in rec.basis)
        f, o = (forecast.get((e.analysis, e.finding.subject, e.finding.metric))
                for e in (first, second))
        if f is None or o is None:
            continue
        step = next(s for s in o.finding.evidence.steps if s.code == "ranking.forecast")
        out.append(Pick(rec, first.as_of, first.finding.metric, f, o,
                        float(step.values["exposure"])))
    return out
