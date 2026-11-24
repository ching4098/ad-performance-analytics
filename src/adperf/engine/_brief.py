"""The brief: a day's recommendations as predictions about next week, ranked and capped.

A recommendation compares two segments' rates over the last window. Each segment also has a
forecast for next week (SegmentRanking logs both), so a recommendation carries a prediction:
next week the favoured segment's rate should beat the other's by about the forecast gap.
That prediction is what the brief ranks on and what follow-up scores. Nothing here is stored.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, Literal

from . import _ledger
from ._capability import Z80
from ._ledger import ensure_schema
from ._run import _recommend
from ._types import Estimate, Interval, Metric, Recommendation
from ._words import _money, _n, _value

if TYPE_CHECKING:
    import duckdb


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
        return (str(self.favoured.analysis), f.subject.entity, f.subject.segment, o.subject.segment)


def picks(estimates: list[Estimate], recs: list[Recommendation]) -> list[Pick]:
    """Pair each recommendation with the next-week forecasts of its two segments.

    A recommendation whose segments have no forecast (no volume expected next week) has
    nothing to predict and is left out."""
    by_id = {e.estimate_id: e for e in estimates}
    forecast = {
        (e.analysis, e.finding.subject, e.finding.metric): e
        for e in estimates
        if e.is_prediction and e.finding.subject.segment.values
    }
    out = []
    for rec in recs:
        first, second = (by_id[i] for i in rec.basis)
        f, o = (
            forecast.get((e.analysis, e.finding.subject, e.finding.metric)) for e in (first, second)
        )
        if f is None or o is None:
            continue
        step = next(s for s in o.finding.evidence.steps if s.code == "ranking.forecast")
        out.append(
            Pick(rec, first.as_of, first.finding.metric, f, o, float(step.values["exposure"]))
        )
    return out


@dataclass(frozen=True)
class FollowUp:
    """An approved recommendation, scored as the prediction it made about the next week.

    Assumes the person acted on it (a placeholder: whether to ask is a product decision).
    The outcome is the two segments' rates as they happened, so it says whether the advice
    held, not what acting on it caused.
    """

    pick: Pick
    favoured_actual: float | None = None
    other_actual: float | None = None

    @property
    def resolved(self) -> bool:
        return self.favoured_actual is not None and self.other_actual is not None

    @property
    def effect_actual(self) -> float | None:
        """The gain the move would have brought at the rates that happened, on the volume
        that was forecast (the same volume `Pick.effect` uses)."""
        if self.favoured_actual is None or self.other_actual is None:
            return None
        m = self.pick.metric
        gap = _rate(m, self.favoured_actual) - _rate(m, self.other_actual)
        return gap * self.pick.volume


@dataclass(frozen=True)
class Brief:
    """The day's open recommendations, best first, at most `limit` of them, and the
    approved ones whose week was scored in the last 7 days, those that did not hold first."""

    as_of: date
    limit: int
    items: tuple[Pick, ...]
    held_back: int
    follow_ups: tuple[FollowUp, ...]


def _picks_on(
    con: duckdb.DuckDBPyConnection, as_of: date, entity_keys: list[str] | None = None
) -> list[Pick]:
    estimates = _ledger.current_estimates(con, as_of, entity_keys)
    return picks(estimates, _recommend(estimates))


def brief(con: duckdb.DuckDBPyConnection, *, as_of: date | None = None, limit: int = 5) -> Brief:
    """The day's recommendations, surest large gains first (`Pick.rank_key`), capped at
    `limit` (5 is a placeholder: the cap is a product decision), and the follow-up of every
    approved recommendation whose next week has been scored. Reads only logged answers, so
    `run` must have answered `as_of` first. Advice already decided on is not shown again."""
    ensure_schema(con)
    if as_of is None:
        row = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()
        as_of = row[0] if row else None
    if as_of is None:
        raise ValueError("nothing has been run yet; run `adperf run` first")
    ups = follow_ups(con, as_of=as_of)
    decided = {u.pick.advice for u in ups} | {
        p.advice for p in _decided_picks(con, as_of, verdict="rejected")
    }
    open_ = [p for p in _picks_on(con, as_of) if p.advice not in decided]
    ranked = sorted(
        open_, key=lambda p: (tuple(-k for k in p.rank_key), p.recommendation.recommendation_id)
    )
    recent = as_of - timedelta(days=7)
    scored = sorted(
        (u for u in ups if u.resolved and u.pick.resolves_on > recent),
        key=lambda u: (
            (u.effect_actual or 0.0) > 0,
            -u.pick.resolves_on.toordinal(),
            u.pick.recommendation.recommendation_id,
        ),
    )
    return Brief(as_of, limit, tuple(ranked[:limit]), max(0, len(ranked) - limit), tuple(scored))


def _decided_picks(
    con: duckdb.DuckDBPyConnection, as_of: date, *, verdict: Literal["approved", "rejected"]
) -> list[Pick]:
    """The picks behind each decision made on a day on or before `as_of`."""
    rows = con.execute(
        "SELECT recommendation_id, basis FROM engine.decisions WHERE verdict = ? ORDER BY 1",
        [verdict],
    ).fetchall()
    by_day: dict[date, dict[str, str]] = {}  # day -> recommendation id -> entity key
    for rid, basis in rows:
        first = _ledger.get_estimate(con, basis[0])
        if first.as_of <= as_of:
            by_day.setdefault(first.as_of, {})[rid] = first.finding.subject.entity.key
    out = []
    for day, ids in sorted(by_day.items()):
        out += [
            p
            for p in _picks_on(con, day, sorted(set(ids.values())))
            if p.recommendation.recommendation_id in ids
        ]
    return out


def follow_ups(con: duckdb.DuckDBPyConnection, *, as_of: date) -> list[FollowUp]:
    """Every recommendation approved on or before `as_of`, with its outcome once the week it
    predicted has been scored."""
    ensure_schema(con)
    picks = _decided_picks(con, as_of, verdict="approved")
    if not picks:
        return []
    actual = {s.estimate_id: s.actual for s in _ledger.scores(con, as_of=as_of)}
    return [
        FollowUp(p, actual.get(p.favoured.estimate_id), actual.get(p.other.estimate_id))
        for p in picks
    ]


def _gained(m: Metric) -> str:
    """What a move between segments gains: ranking on cost per conversion gains conversions."""
    return "conversions" if m is Metric.CPA else m.numerator


def _effect_words(p: Pick) -> str:
    den = p.other.finding.metric.denominator or "impressions"
    num = _gained(p.metric)
    volume = f"{_money(p.volume)} of spend" if p.metric is Metric.CPA else f"{_n(p.volume)} {den}"
    lo, hi = p.effect_range
    return (
        f"Next week {p.other.finding.subject.segment.label()} should get about {volume}; "
        f"at {p.favoured.finding.subject.segment.label()}'s rate that would bring about "
        f"{p.effect:,.0f} more {num} (80% range {lo:,.0f} to {hi:,.0f})."
    )


def brief_lines(b: Brief) -> list[str]:
    """The brief as plain text: the CLI prints it and the app can show it as is."""
    lines = [f"Brief for {b.as_of}"]
    if not b.items:
        lines.append("  Nothing to decide today.")
    for i, p in enumerate(b.items, 1):
        lines.append(f"  {i}. {p.recommendation.action}")
        chance = "over 95%" if p.confidence > 0.95 else f"{p.confidence:.0%}"
        lines.append(f"     {_effect_words(p)} Chance it holds: {chance}.")
        lines.append(f"     id {p.recommendation.recommendation_id}")
    if b.held_back:
        lines.append(f"  {b.held_back} more recommendation(s) held back; `adperf run` lists all.")
    if len(b.follow_ups) > b.limit:
        held = sum((u.effect_actual or 0.0) > 0 for u in b.follow_ups)
        lines.append(
            f"  {len(b.follow_ups)} approved recommendation(s) were scored in the last "
            f"7 days and {held} held. Showing {b.limit}: any that did not hold first, "
            "then the latest."
        )
    for u in b.follow_ups[: b.limit]:
        p, m = u.pick, u.pick.metric
        a, o = (e.finding.subject.segment.label() for e in (p.favoured, p.other))
        t = p.favoured.finding.commitment.target  # type: ignore[union-attr]
        gain = u.effect_actual or 0.0
        who = p.favoured.finding.subject.entity.label()
        lines.append(
            f'  Follow-up on {p.recommendation.recommendation_id} (approved): for "{who}" '
            f"from {t.date_from:%d %b} to {t.date_to:%d %b} it expected {a} at "
            f"{_value(m, p.favoured.value.point)} and {o} at "
            f"{_value(m, p.other.value.point)}. They came out at "
            f"{_value(m, u.favoured_actual)} and {_value(m, u.other_actual)}. "  # type: ignore[arg-type]
            + (
                f"It held: the move would have brought about {gain:,.0f} more {_gained(m)}"
                if gain > 0
                else f"It did not hold: the move would have lost about {-gain:,.0f} {_gained(m)}"
            )
            + f", against {p.effect:,.0f} more expected."
        )
    return lines
