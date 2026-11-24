"""What the data supports, and the analyses that run on it. Pure: frames in, Findings out.

A capability is the verdict of an analysis's own `requires` on a DataProfile measured
from the snapshot. The same verdict prints in `adperf capabilities` and gates `run`.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from statistics import NormalDist
from typing import Literal, Protocol

import numpy as np
import pandas as pd

from ._ledger import MEASURES, Snapshot
from ._types import (
    TOTAL,
    AnalysisKey,
    Breakdown,
    Commitment,
    Entity,
    EntityLevel,
    Evidence,
    Finding,
    Flag,
    Interval,
    Metric,
    Segment,
    Step,
    Subject,
    Target,
)

Z80 = 1.2815515655446004  # standard normal quantile for a central 80% interval

# --------------------------------------------------------------------------- profile


@dataclass(frozen=True)
class CutProfile:
    breakdown: Breakdown
    level: EntityLevel
    entities: int
    segments: int
    days: int
    present: frozenset[str]
    clicks: float
    conversions: float
    median_events_per_cell: float


@dataclass(frozen=True)
class DataProfile:
    as_of: date
    snapshot_id: str
    date_min: date | None
    date_max: date | None
    cuts: tuple[CutProfile, ...]
    #: age_days -> conversions in versions observed at exactly that age, over cells that
    #: were uploaded more than once. Empty if no cell was ever re-uploaded.
    restated_conversions_by_age: dict[int, float]
    max_restated_age: int
    currencies: frozenset[str]

    def cut(self, breakdown: Breakdown) -> CutProfile | None:
        return next((c for c in self.cuts if c.breakdown == breakdown), None)


def profile(snap: Snapshot) -> DataProfile:
    stats = snap.cut_stats()
    cuts = tuple(
        CutProfile(
            breakdown=Breakdown.parse(r.breakdown),
            level="ad" if r.has_ads else "campaign",
            entities=int(r.ads if r.has_ads else r.campaigns),
            segments=int(r.segments),
            days=int(r.days),
            present=frozenset(m for m in MEASURES if getattr(r, f"n_{m}") > 0),
            clicks=float(r.clicks),
            conversions=float(r.conversions),
            median_events_per_cell=float(r.median_events),
        )
        for r in stats.itertuples()
    )
    hist = snap.restatements("campaign", max_age_days=60)
    by_age: dict[int, float] = {}
    if not hist.empty:
        versions = hist.groupby(["platform", "account_key", "entity_key", "date"])["age_days"]
        restated = hist[versions.transform("count") > 1]
        by_age = {
            int(a): float(v) for a, v in restated.groupby("age_days")["conversions"].sum().items()
        }
    return DataProfile(
        as_of=snap.as_of,
        snapshot_id=snap.snapshot_id,
        date_min=min(stats["date_min"]).date() if len(stats) else None,
        date_max=max(stats["date_max"]).date() if len(stats) else None,
        cuts=cuts,
        restated_conversions_by_age=by_age,
        max_restated_age=max(by_age, default=0),
        currencies=frozenset(
            c for cs in stats["currencies"] if isinstance(cs, list | np.ndarray) for c in cs
        ),
    )


# --------------------------------------------------------------------------- requirements


@dataclass(frozen=True)
class Scope:
    breakdown: Breakdown
    level: EntityLevel


@dataclass(frozen=True)
class Requirement:
    """`check` returns None when it holds, or one sentence saying what to supply."""

    name: str
    check: Callable[[DataProfile, Scope], str | None]


def _missing_cut(scope: Scope) -> str:
    what = f"broken down by {scope.breakdown.key}" if scope.breakdown.dims else "with totals"
    return f"No export {what} has been uploaded."


def has(*columns: str) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        missing = [c for c in columns if c not in cut.present]
        return f"The export has no {', '.join(missing)} column." if missing else None

    return Requirement(f"has({', '.join(columns)})", check)


def segmented() -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        if scope.breakdown.dims:
            return None
        return (
            "Upload an export broken down by a segment (device, age, placement, ...); "
            "map the column with --dimension name=Header if it is not recognised."
        )

    return Requirement("segmented", check)


def min_segments(n: int) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        if cut.segments >= n:
            return None
        return f"Only {cut.segments} segment(s) in the export; at least {n} are needed."

    return Requirement(f"min_segments({n})", check)


def min_events(column: str, n: float) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        have = cut.conversions if column == "conversions" else cut.clicks
        if have >= n:
            return None
        return f"Only {have:,.0f} {column} so far; at least {n:,.0f} are needed."

    return Requirement(f"min_events({column}, {n:g})", check)


def restated_history(horizon_days: int, min_conversions: float) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        seen = max(
            (v for a, v in prof.restated_conversions_by_age.items() if a >= horizon_days),
            default=0.0,
        )
        if seen >= min_conversions:
            return None
        return (
            f"Needs the same dates uploaded again {horizon_days} or more days after "
            f"delivery, holding {min_conversions:,.0f}+ conversions in all; the engine "
            "learns how late conversions arrive from what changed."
        )

    return Requirement(f"restated_history({horizon_days}, {min_conversions:g})", check)


# --------------------------------------------------------------------------- analyses


class Analysis(Protocol):
    """Declares what it needs and returns Findings. It does not read the warehouse, log
    predictions, apply calibration or write prose."""

    @property
    def title(self) -> str: ...

    @property
    def key(self) -> AnalysisKey: ...

    @property
    def requires(self) -> tuple[Requirement, ...]: ...

    def scopes(self, prof: DataProfile) -> list[Scope]: ...

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]: ...


@dataclass(frozen=True)
class Capability:
    analysis: Analysis
    scope: Scope
    unmet: tuple[str, ...]

    @property
    def supported(self) -> bool:
        return not self.unmet


def detect(prof: DataProfile, analyses: tuple[Analysis, ...]) -> list[Capability]:
    """For each analysis and each of its scopes, evaluate `requires`. The only evaluator."""
    out = []
    for analysis in analyses:
        for scope in analysis.scopes(prof):
            unmet = tuple(m for r in analysis.requires if (m := r.check(prof, scope)))
            out.append(Capability(analysis, scope, unmet))
    return out


def _upload_ids(lists: pd.Series) -> tuple[str, ...]:
    return tuple(sorted({u for ids in lists for u in ids}))


def _prior_strength(n: pd.Series, d: pd.Series, expected: pd.Series) -> float:
    """How many trials the expectation is worth: method of moments on the spread of
    observed rates around it, beyond what binomial noise explains."""
    observed = n / d
    excess = (d * ((observed - expected) ** 2 - expected * (1 - expected) / d)).sum()
    tau2 = max(excess / d.sum(), 1e-12)
    return float(np.clip((expected * (1 - expected)).mean() / tau2 - 1, 1.0, 1e7))


def _additive_expectation(g: pd.DataFrame) -> pd.Series:
    """entity rate x segment rate / overall rate, each lightly smoothed."""
    rate = g["n"].sum() / g["d"].sum()
    pseudo = 10.0 / max(rate, 1e-9)  # ten pseudo-events of the overall rate

    def smoothed(by: str) -> pd.Series:
        s = g.groupby(by)[["n", "d"]].transform("sum")
        return (s["n"] + rate * pseudo) / (s["d"] + pseudo)

    return (smoothed("entity_key") * smoothed("segment") / max(rate, 1e-12)).clip(1e-9, 1 - 1e-9)


def _relative_drift(cells: pd.DataFrame, split: pd.Timestamp) -> float:
    """Variance of a cell's rate from one period to the next, relative to the rate squared,
    beyond what binomial noise explains: the older part of the window against the newer."""
    keys = ["entity_key", "segment"]
    halves = cells.assign(newer=cells["date"] >= split).pivot_table(
        index=keys, columns="newer", values=["n", "d"], aggfunc="sum"
    )
    if halves.shape[1] < 4:
        return 0.0
    halves = halves.dropna()
    n1, d1, n2, d2 = (
        halves[(c, h)] for c, h in (("n", False), ("d", False), ("n", True), ("d", True))
    )
    ok = (d1 > 0) & (d2 > 0)
    n1, d1, n2, d2 = n1[ok], d1[ok], n2[ok], d2[ok]
    p = ((n1 + n2) / (d1 + d2)).clip(1e-9, 1 - 1e-9)
    binom = p * (1 - p) * (1 / d1 + 1 / d2)
    weight = d1 * d2 / (d1 + d2)
    excess = (weight * ((n1 / d1 - n2 / d2) ** 2 - binom)).sum()
    return float(max(excess / (2 * (weight * p**2).sum()), 0.0)) if weight.sum() else 0.0


def _with_drift(a: float, b: float, drift: float) -> tuple[float, float]:
    """The Beta with the same mean whose variance also carries `drift` x mean squared."""
    p = a / (a + b)
    var = p * (1 - p) / (a + b + 1) + drift * p**2
    s = max(p * (1 - p) / var - 1, 1.0)
    return p * s, (1 - p) * s


def _beta_binomial_interval(a: float, b: float, trials: int, level: float) -> tuple[int, int]:
    """Central `level` interval of a Beta-binomial count, exact up to 5,000 trials."""
    tail = (1 - level) / 2
    if trials > 5000:
        mean = trials * a / (a + b)
        var = trials * a * b * (a + b + trials) / ((a + b) ** 2 * (a + b + 1))
        half = NormalDist().inv_cdf(1 - tail) * math.sqrt(var)
        return max(0, int(mean - half)), min(trials, math.ceil(mean + half))
    k = np.arange(trials)
    step = np.log(trials - k) + np.log(k + a) - np.log(k + 1) - np.log(trials - k - 1 + b)
    logp = np.concatenate([[0.0], np.cumsum(step)])
    p = np.exp(logp - logp.max())
    cdf = np.cumsum(p) / p.sum()
    return int(np.searchsorted(cdf, tail)), int(np.searchsorted(cdf, 1 - tail))


def _gamma_poisson_interval(a: float, b: float, exposure: float, level: float) -> tuple[int, int]:
    """Central `level` interval of a Poisson count at `exposure` whose rate is Gamma(a, b):
    a negative binomial, summed term by term."""
    tail = (1 - level) / 2
    q = exposure / (b + exposure)
    mean = a * q / (1 - q)
    top = int(mean + 12 * math.sqrt(mean / (1 - q)) + 20)
    k = np.arange(top)
    step = np.log(k + a) - np.log(k + 1) + math.log(q)
    logp = np.concatenate([[a * math.log(1 - q)], a * math.log(1 - q) + np.cumsum(step)])
    cdf = np.cumsum(np.exp(logp))
    return int(np.searchsorted(cdf, tail)), int(np.searchsorted(cdf, 1 - tail))


def _pooled_share_by_age(snap: Snapshot, horizon: int) -> dict[int, float]:
    """The pooled delay curve (`_pooled_share`) as {age: share}. Empty until some day has
    been re-uploaded that late and the matured days hold 100 conversions at the horizon."""
    hist = snap.restatements("campaign", max_age_days=2 * horizon)
    if hist.empty:
        return {}
    wide, final = _matured(hist, horizon)
    matured = final.notna()
    if final[matured].sum() < 100:
        return {}
    share = _pooled_share(wide.ffill(axis=1)[matured], final[matured], horizon)
    return {a: float(v) for a, v in enumerate(share)}


#: Conversions a cell needs before its cost per conversion is shown. Measured on Criteo:
#: under 40, a 28-day cost per conversion has a relative standard error above 20%
#: (docs/findings/2026-11-segment-defaults.md). A rate needs 30 events.
CPA_MIN_CONVERSIONS = 40.0
RATE_MIN_EVENTS = 30.0
#: Spend is counted in units that buy this many conversions at the cut's pooled rate, so
#: conversions per unit stay far below one and the Beta is, to rounding, the Gamma.
_COST_UNIT_RATE = 1e-6


def _counted(metric: Metric) -> tuple[str, str]:
    """(events, exposure) whose rate the ranking estimates. Cost per conversion is ranked as
    conversions per unit of spend and shown inverted."""
    if metric is Metric.CPA:
        return "conversions", "spend"
    return metric.numerator, metric.denominator or "impressions"


@dataclass(frozen=True)
class SegmentRanking:
    """Rank the segments inside each campaign (or ad), with intervals, and forecast each
    cell's value over the next `forecast_days`, so the answers get scored.

    Segments are compared within one campaign, never across campaigns: campaigns sell
    different things, so a cross-campaign pick mostly reports which one is cheap. The
    ranking interval is about the window. The forecast is about the next week, so it also
    carries the drift between periods and the noise of a week's volume.
    """

    metric: Metric
    window_days: int = 28
    interval_level: float = 0.8
    immature_days: int = 7
    forecast_days: int = 7

    @property
    def title(self) -> str:
        return f"Which segment is best in each campaign, by {self.metric.words}"

    @property
    def key(self) -> AnalysisKey:
        return AnalysisKey(
            "segment_ranking", 3, f"metric={self.metric.name.lower()},window={self.window_days}"
        )

    @property
    def min_events(self) -> float:
        """Events a cell needs before its answer is more than the pooled one."""
        return CPA_MIN_CONVERSIONS if self.metric is Metric.CPA else RATE_MIN_EVENTS

    @property
    def requires(self) -> tuple[Requirement, ...]:
        events, exposure = _counted(self.metric)
        return (segmented(), has(events, exposure), min_segments(2), min_events(events, 100.0))

    def scopes(self, prof: DataProfile) -> list[Scope]:
        cuts = [Scope(c.breakdown, c.level) for c in prof.cuts if c.breakdown.dims]
        return cuts or [Scope(TOTAL, "campaign")]

    def _matured_share(self, snap: Snapshot, cells: pd.DataFrame) -> pd.Series:
        """Share of each day's eventual conversions that has usually arrived by now: 1 for
        matured days, and for every day when the events do not arrive late."""
        if _counted(self.metric)[0] != "conversions":
            return pd.Series(1.0, index=cells.index)
        age = (pd.Timestamp(snap.as_of) - cells["date"]).dt.days
        return age.map(_pooled_share_by_age(snap, self.immature_days)).fillna(1.0)

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        date_from = snap.as_of - timedelta(days=self.window_days - 1)
        cells = snap.cells(scope.breakdown, scope.level, date_from=date_from, date_to=snap.as_of)
        events, exposure = _counted(self.metric)
        cost = self.metric is Metric.CPA
        cells = cells[cells[exposure].fillna(0) > 0].copy()
        if cells.empty:
            return []
        cells["n"] = cells[events].fillna(0.0)
        unit = _COST_UNIT_RATE * cells[exposure].sum() / max(cells["n"].sum(), 1.0) if cost else 1.0

        def shown(rate: float) -> float:
            """A rate of events per counting unit, as the metric the user reads."""
            return unit / rate if cost else rate

        cells["x"] = cells[exposure] / unit
        cells["d"] = cells["x"] * self._matured_share(snap, cells)
        first = cells["date"].min()
        drift = _relative_drift(cells, first + (cells["date"].max() - first) / 2)
        span = (snap.as_of - max(date_from, first.date())).days + 1
        keys = ["platform", "account_key", "entity_key", "segment"]
        g = cells.groupby(keys, as_index=False).agg(
            n=("n", "sum"),
            d=("d", "sum"),
            x=("x", "sum"),
            entity_name=("entity_name", "max"),
            rows=("date", "count"),
            date_min=("date", "min"),
            date_max=("date", "max"),
            upload_ids=("upload_ids", _upload_ids),
        )
        expected = _additive_expectation(g)
        k = _prior_strength(g["n"], g["d"], expected)
        a = expected * k + g["n"]
        b = (1 - expected) * k + g["d"] - g["n"]
        point = a / (a + b)
        sd = np.sqrt(1 / a + 1 / b)
        logit = np.log(a / b)
        lo = 1 / (1 + np.exp(-(logit - Z80 * sd)))
        hi = 1 / (1 + np.exp(-(logit + Z80 * sd)))
        g = g.assign(expected=expected, a=a, b=b, point=point, lo=lo, hi=hi)
        g["rank"] = g.groupby(keys[:3])["point"].rank(ascending=False, method="first").astype(int)
        by_segment = g.groupby("segment")
        seg_rate = by_segment["n"].transform("sum") / by_segment["x"].transform("sum")
        immature = pd.Timestamp(snap.as_of - timedelta(days=self.immature_days))
        target = Target(
            snap.as_of + timedelta(days=1),
            snap.as_of + timedelta(days=self.forecast_days),
            snap.as_of + timedelta(days=self.forecast_days + self.immature_days),
        )

        findings = []
        for r, segment_rate in zip(g.itertuples(), seg_rate, strict=True):
            thin = r.n < self.min_events
            flags = {Flag.THIN} if thin else set()
            if r.date_max > immature and events == "conversions":
                flags.add(Flag.IMMATURE)
            if cost:
                steps = [
                    Step(
                        "ranking.cost",
                        {
                            "conversions": float(r.n),
                            "spend": float(r.x * unit),
                            "needs": self.min_events,
                        },
                    )
                ]
                if r.d < r.x:
                    steps.append(
                        Step("ranking.matured", {"effective": float(r.d * unit), "den": exposure})
                    )
                steps.append(
                    Step("ranking.cost_pooled", {"expected": shown(r.expected), "k": k * unit})
                )
            else:
                steps = [
                    Step(
                        "ranking.cell",
                        {
                            "n": float(r.n),
                            "d": float(r.x),
                            "rate": float(r.n / r.x),
                            "num": events,
                            "den": exposure,
                        },
                    )
                ]
                if r.d < r.x:
                    steps.append(
                        Step("ranking.matured", {"effective": float(r.d), "den": exposure})
                    )
                steps.append(
                    Step("ranking.pooled", {"expected": float(r.expected), "k": k, "den": exposure})
                )
            steps.append(Step("ranking.shrunk", {"weight": float(r.d / (r.d + k))}))
            subject = Subject(
                Entity(r.platform, r.account_key, scope.level, r.entity_key, r.entity_name or ""),
                Segment.parse(scope.breakdown, r.segment),
            )
            evidence = Evidence(
                int(r.rows),
                float(r.n),
                r.date_min.date(),
                r.date_max.date(),
                r.upload_ids,
                tuple(steps),
            )
            ends = sorted((shown(r.lo), shown(r.hi)))
            findings.append(
                Finding(
                    subject=subject,
                    metric=self.metric,
                    value=Interval(shown(r.point), ends[0], ends[1], self.interval_level),
                    evidence=evidence,
                    flags=frozenset(flags),
                    rank=int(r.rank),
                )
            )
            trials = round(r.x * self.forecast_days / span)
            if trials < 1 or (cost and thin):
                continue  # below the floor no cost per conversion is shown, so none is forecast
            fa, fb = _with_drift(r.a, r.b, drift)
            if cost:
                f_lo, f_hi = _gamma_poisson_interval(fa, fb, trials, self.interval_level)
                # A week with no conversion has no cost per conversion and is never scored.
                f_lo, f_hi = max(f_lo, 1), max(f_hi, 1)
            else:
                f_lo, f_hi = _beta_binomial_interval(fa, fb, trials, self.interval_level)
            ends = sorted(shown(c / trials) for c in (f_lo, f_hi))
            ahead = (
                Step("ranking.drift", {"relative_sd": math.sqrt(drift)}),
                Step(
                    "ranking.forecast",
                    {
                        "days": self.forecast_days,
                        "trials": trials,
                        "exposure": trials * unit,
                        "den": exposure,
                        "a": fa,
                        "b": fb,
                    },
                ),
            )
            findings.append(
                Finding(
                    subject=subject,
                    metric=self.metric,
                    value=Interval(
                        shown(r.point),
                        min(ends[0], shown(r.point)),
                        max(ends[1], shown(r.point)),
                        self.interval_level,
                    ),
                    evidence=replace(evidence, steps=(*evidence.steps, *ahead)),
                    flags=frozenset(flags),
                    commitment=Commitment(
                        target,
                        {"naive": shown(r.n / r.x), "segment": shown(segment_rate)},
                        "thin" if thin else "usable",
                        float(trials * r.point),
                    ),
                )
            )
        return findings


def ranking_metric(cut: CutProfile) -> Metric:
    """The metric segments are ranked on by default, from what the export contains.

    Click rate wherever there are impressions: on the Criteo replay it answered 96% of
    campaigns, its clear picks held the next week 85% of the time, and a campaign's own
    pick beat one segment for all by 12%. Cost per conversion answered 30% and conversion
    rate 36%, and neither beat the one-segment pick (docs/findings/2026-11-segment-defaults.md).
    """
    return Metric.CTR if {"clicks", "impressions"} <= cut.present else Metric.CVR


def ranked_by_default(metric: Metric) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        cut = prof.cut(scope.breakdown)
        chosen = ranking_metric(cut) if cut else metric
        if chosen is metric:
            return None
        has = "has" if chosen is Metric.CTR else "has no"
        return f"Segments are ranked by {chosen.words} instead: the export {has} impressions."

    return Requirement(f"ranked_by_default({metric.name.lower()})", check)


@dataclass(frozen=True)
class DefaultSegmentRanking(SegmentRanking):
    """A SegmentRanking that runs only on the cuts whose default metric is its own."""

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (*super().requires, ranked_by_default(self.metric))


@dataclass(frozen=True)
class _DelayHistory:
    """What the matured campaign-days (those re-uploaded at or past the horizon) say.

    Per age a < horizon: the share of the horizon count seen by a, pooled and per campaign
    (shrunk toward pooled). Per campaign: horizon conversions per click, shrunk toward
    pooled. `kappa` is how much a day's conversion rate wanders around its campaign's
    (gamma shape; large = steady). Per age: the log spread of forecasts on big cells.
    """

    pooled_share: np.ndarray
    share: pd.DataFrame  # campaign key x age
    pooled_rate: float
    rate: pd.Series  # campaign key -> conversions per click by the horizon
    kappa: float
    spread: np.ndarray
    own_final: pd.Series
    own_rows: pd.Series


_SERIES = ["platform", "account_key", "entity_key", "date"]


def _matured(raw: pd.DataFrame, h: int) -> tuple[pd.DataFrame, pd.Series]:
    """Each campaign-day's conversions by age (0 to 2h), and its count at the horizon: the
    first version at or past it, NaN for days not yet re-uploaded that late."""
    wide = raw.pivot_table(
        index=_SERIES, columns="age_days", values="conversions", aggfunc="sum"
    ).reindex(columns=range(2 * h + 1))
    return wide, wide.loc[:, h:].bfill(axis=1)[h]


def _pooled_share(known: pd.DataFrame, final: pd.Series, h: int) -> np.ndarray:
    """The pooled delay curve: per age a < h, the share of the matured days' horizon count
    that had arrived by a. `known` is the count known at each age, over matured days."""
    share = np.empty(h)
    for a in range(h):
        ok = known[a].notna()
        share[a] = known[a][ok].sum() / max(final[ok].sum(), 1e-9)
    return share


def _delay_history(raw: pd.DataFrame, h: int, shrink: float) -> _DelayHistory:
    by_campaign = [0, 1, 2]
    wide, final = _matured(raw, h)
    known = wide.ffill(axis=1)  # value known at each age: the latest version so far
    clicks = raw.groupby(_SERIES)["clicks"].last().reindex(final.index)
    matured = final.notna()
    m_known, m_final, m_clicks = known[matured], final[matured], clicks[matured]
    priced = m_clicks.fillna(0) > 0

    pooled_rate = float(m_final[priced].sum() / max(m_clicks[priced].sum(), 1e-9))
    camp_final = m_final[priced].groupby(level=by_campaign).sum()
    camp_clicks = m_clicks[priced].groupby(level=by_campaign).sum()
    # Pseudo-clicks from how far campaign rates spread beyond binomial noise: campaigns
    # differ a lot, so a few hundred clicks of its own outweigh the pooled rate.
    p = min(max(pooled_rate, 1e-9), 1 - 1e-9)
    excess = float((camp_clicks * ((camp_final / camp_clicks - p) ** 2) - p * (1 - p)).sum())
    tau2 = max(excess / max(float(camp_clicks.sum()), 1e-9), 1e-12)
    pseudo_clicks = float(np.clip(p * (1 - p) / tau2 - 1, 1.0, 1e7))
    rate = (camp_final + pseudo_clicks * pooled_rate) / (camp_clicks + pseudo_clicks)

    pooled_share = _pooled_share(m_known, m_final, h)
    share = {}
    for a in range(h):
        ok = m_known[a].notna()
        seen, fin = m_known[a][ok], m_final[ok]
        sums = pd.DataFrame({"seen": seen, "final": fin}).groupby(level=by_campaign).sum()
        share[a] = (sums["seen"] + shrink * pooled_share[a]) / (sums["final"] + shrink)

    # Day-to-day wander of the rate, by moments: Var(final) = E + E^2 / kappa.
    expected = (
        m_clicks[priced] * rate.reindex(m_final[priced].index.droplevel("date")).to_numpy()
    ).to_numpy()
    actual = m_final[priced].to_numpy()
    excess = float(((actual - expected) ** 2 - actual).sum())
    kappa = float(np.clip(np.sum(expected**2) / max(excess, 1e-9), 0.1, 1e3))

    hist = _DelayHistory(
        pooled_share,
        pd.DataFrame(share),
        pooled_rate,
        rate,
        kappa,
        np.full(h, 0.15),
        m_final.groupby(level=by_campaign).sum(),
        m_final.groupby(level=by_campaign).count(),
    )
    for a in range(h):
        big = m_known[a].notna() & (m_final >= 20)
        if big.sum() < 10:
            continue
        keys = m_final[big].index.droplevel("date")
        point, _, _ = _delay_point(
            hist, keys, a, m_known[a][big].to_numpy(), m_clicks[big].to_numpy()
        )
        hist.spread[a] = float(np.log((m_final[big].to_numpy() + 0.5) / (point + 0.5)).std())
    return hist


def _delay_share(hist: _DelayHistory, keys: pd.Index, a: int) -> np.ndarray:
    col = hist.share[a] if a in hist.share else pd.Series(dtype=float)
    return np.maximum(col.reindex(keys).fillna(hist.pooled_share[a]).to_numpy(dtype=float), 1e-3)


def _delay_point(
    hist: _DelayHistory, keys: pd.Index, a: int, seen: np.ndarray, clicks: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For cells of age `a`: the forecast at the horizon, the variance of what is still to
    come, and the old seen / share forecast.

    The day's final count is Poisson(lam) with lam ~ Gamma(kappa, kappa / E), E = clicks x
    the campaign's rate. What has been seen, Poisson(lam x share), updates lam, so a day
    with none seen yet is forecast below E, and a busy day above it. Cells with no clicks
    known fall back to seen / share.
    """
    share = _delay_share(hist, keys, a)
    own_curve = seen / share
    has_clicks = np.nan_to_num(clicks, nan=0.0) > 0
    rate = hist.rate.reindex(keys).fillna(hist.pooled_rate).to_numpy(dtype=float)
    expected = np.maximum(np.nan_to_num(clicks, nan=0.0) * rate, 1e-9)
    shape = hist.kappa + seen
    left = (1 - np.minimum(share, 1.0)) * shape / (hist.kappa / expected + share)
    point = np.where(has_clicks, seen + left, own_curve)
    var = np.where(has_clicks, left + left**2 / shape, own_curve - seen)
    return point, var, own_curve


@dataclass(frozen=True)
class DelayForecast:
    """Forecast each campaign's conversions at the horizon for recent days, including days
    with none seen yet, from the early count and the day's clicks.

    The campaign's share-seen-by-age curve and its conversions per click are both learned
    from matured days and shrunk toward the pooled ones. Days with nothing seen and no
    clicks are not forecast.
    """

    horizon_days: int = 7
    shrink: float = 50.0
    interval_level: float = 0.8

    @property
    def title(self) -> str:
        return (
            f"Conversions by day {self.horizon_days} after delivery "
            f"({horizon_name(self.horizon_days)} forecast)"
        )

    @property
    def key(self) -> AnalysisKey:
        return AnalysisKey("delay_forecast", 2, f"horizon={self.horizon_days}")

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (has("conversions"), restated_history(self.horizon_days, 200.0))

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return [Scope(TOTAL, "campaign")]

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        h = self.horizon_days
        hist = _delay_history(snap.restatements("campaign", max_age_days=2 * h), h, self.shrink)
        start = snap.as_of - timedelta(days=h - 1)
        now = snap.totals("campaign", date_from=start, date_to=snap.as_of)
        now = now[(now["conversions"].fillna(0) >= 1) | (now["clicks"].fillna(0) > 0)]
        if now.empty:
            return []
        now = now.assign(age=[(snap.as_of - t.date()).days for t in now["date"]])
        findings = []
        for a, cells in now.groupby("age"):
            a = int(a)
            keys = pd.MultiIndex.from_frame(cells[["platform", "account_key", "entity_key"]])
            seen = cells["conversions"].fillna(0).to_numpy(dtype=float)
            clicks = cells["clicks"].to_numpy(dtype=float)
            point, var, own_curve = _delay_point(hist, keys, a, seen, clicks)
            sd = np.sqrt(hist.spread[a] ** 2 + var / (point + 0.5) ** 2)
            centre = np.log(point + 0.5)
            lo = np.maximum(seen, np.exp(centre - Z80 * sd) - 0.5)
            hi = np.maximum(np.exp(centre + Z80 * sd) - 0.5, point)
            share = _delay_share(hist, keys, a)
            rate = hist.rate.reindex(keys).fillna(hist.pooled_rate).to_numpy(dtype=float)
            for i, r in enumerate(cells.itertuples()):
                findings.append(
                    self._finding(
                        r,
                        a,
                        hist,
                        float(seen[i]),
                        float(point[i]),
                        float(lo[i]),
                        float(hi[i]),
                        float(share[i]),
                        float(rate[i]),
                        float(own_curve[i]),
                    )
                )
        return findings

    def _finding(
        self,
        r,
        a: int,
        hist: _DelayHistory,
        seen: float,
        point: float,
        lo: float,
        hi: float,
        share: float,
        rate: float,
        own_curve: float,
    ) -> Finding:
        h = self.horizon_days
        t = r.date.date()
        ckey = (r.platform, r.account_key, r.entity_key)
        own = float(hist.own_final.get(ckey, 0.0))
        clicks = 0.0 if pd.isna(r.clicks) else float(r.clicks)
        spend = 0.0 if pd.isna(r.spend) else float(r.spend)
        flags = {Flag.IMMATURE}
        if not own:
            flags.add(Flag.NO_OWN_CURVE)
        # A file with no spend column says nothing about cost, so the step is left out.
        cost = (
            (
                Step(
                    "delay.cost",
                    {
                        "spend": spend,
                        "cpa_forecast": spend / point,
                        # no cost per conversion today until a conversion is seen
                        **({"cpa_now": spend / seen} if seen else {}),
                    },
                ),
            )
            if spend > 0 and point > 0
            else ()
        )
        steps = (
            Step("delay.seen", {"seen": seen, "age": a}),
            Step(
                "delay.share",
                {
                    "share": share,
                    "own_conversions": own,
                    "pooled_share": float(hist.pooled_share[a]),
                    "shrink": self.shrink,
                },
            ),
            Step(
                "delay.rate",
                {"clicks": clicks, "rate": rate, "expected": clicks * rate, "kappa": hist.kappa},
            ),
            Step("delay.forecast", {"point": point, "horizon": h}),
            *cost,
        )
        return Finding(
            subject=Subject(
                Entity(r.platform, r.account_key, "campaign", r.entity_key, r.entity_name or ""),
                Segment(TOTAL),
            ),
            metric=Metric.CONVERSIONS,
            value=Interval(point, lo, hi, self.interval_level),
            evidence=Evidence(
                int(hist.own_rows.get(ckey, 0)), own, t, t, tuple(r.upload_ids), steps
            ),
            flags=frozenset(flags),
            commitment=Commitment(
                Target(t, t, t + timedelta(days=h)),
                {
                    "naive": seen,
                    "pooled_curve": seen / max(hist.pooled_share[a], 1e-3),
                    "own_curve": own_curve,
                },
                f"age={a}d" if seen >= 1 else f"age={a}d,none_seen",
                point,
            ),
        )


def _window_correlation(raw: pd.DataFrame, h: int, shrink: float) -> tuple[float, bool]:
    """How far the errors of one campaign's recent days move together, from matured days,
    and whether it was learned forward (True) or, with too few matured days, in-sample.

    The delay is learned from the older half of the matured days, and each window of `h`
    days in the newer half is forecast as if on its last day (day t at age window - t), so
    the forecasts meet days they were not fitted on, as live ones do. Fitted on the same
    days, a campaign's rate absorbs the error its days share, and the correlation reads
    about half as high (findings 2026-11-campaign-totals). Until there are 2h matured days
    the halves are too short, and all days are used for both.

    Method of moments on standardised log errors: the mean product of two different days'
    errors in a window over the mean squared error. 0 means the days miss independently,
    1 that they miss as one.
    """
    wide, final = _matured(raw, h)
    matured = final.notna()
    dates = final.index.get_level_values("date")
    forward = dates[matured].nunique() >= 2 * h
    if forward:
        split = dates[matured].min() + (dates[matured].max() - dates[matured].min()) / 2
        hist = _delay_history(raw[raw["date"] < split], h, shrink)
        matured &= dates >= split
    else:
        hist = _delay_history(raw, h, shrink)
    known, final = wide.ffill(axis=1)[matured], final[matured]
    clicks = raw.groupby(_SERIES)["clicks"].last().reindex(final.index).to_numpy(dtype=float)
    parts = []
    for a in range(h):
        seen = known[a].to_numpy(dtype=float)
        ok = ~np.isnan(seen) & ((seen >= 1) | (np.nan_to_num(clicks) > 0))
        if not ok.any():
            continue
        idx = final.index[ok]
        point, var, _ = _delay_point(hist, idx.droplevel("date"), a, seen[ok], clicks[ok])
        sd = np.maximum(np.sqrt(hist.spread[a] ** 2 + var / (point + 0.5) ** 2), 1e-6)
        z = np.log((final.to_numpy()[ok] + 0.5) / (point + 0.5)) / sd
        frame = idx.to_frame(index=False)
        parts.append(frame.assign(window=frame["date"] + pd.Timedelta(days=a), z=z, sq=z**2, n=1))
    if not parts:
        return 0.0, forward
    w = (
        pd.concat(parts)
        .groupby(["platform", "account_key", "entity_key", "window"])[["z", "sq", "n"]]
        .sum()
    )
    pairs = float((w["n"] * (w["n"] - 1)).sum())
    if pairs == 0:
        return 0.0, forward
    mean_sq = max(float(w["sq"].sum() / w["n"].sum()), 1e-9)
    rho = float(np.clip(float((w["z"] ** 2 - w["sq"]).sum()) / pairs / mean_sq, 0.0, 1.0))
    return rho, forward


@dataclass(frozen=True)
class CampaignTotal:
    """Each campaign's conversions over its recent unmatured days, once late ones arrive,
    and its cost per conversion over them when the upload has spend.

    The point is the sum of the delay forecast's days. The days' errors are not
    independent (a campaign whose conversions run late runs late on every day), so the
    range adds the share of error they have in common, learned from matured days.
    """

    delay: DelayForecast = DelayForecast()
    #: "independent" combines the days as if they missed on their own (for comparison)
    together: Literal["learned", "independent"] = "learned"

    title = "Each campaign's recent conversions once late ones arrive"

    @property
    def key(self) -> AnalysisKey:
        alone = ",together=independent" if self.together == "independent" else ""
        return AnalysisKey("campaign_total", 1, f"horizon={self.delay.horizon_days}{alone}")

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return self.delay.requires

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return self.delay.scopes(prof)

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        days = [f for f in self.delay.run(snap, scope) if f.commitment]
        if not days:
            return []
        h = self.delay.horizon_days
        rho, forward = (
            (0.0, True)
            if self.together == "independent"
            else _window_correlation(
                snap.restatements("campaign", max_age_days=2 * h), h, self.delay.shrink
            )
        )
        # Learned in-sample, rho runs low and the range narrow, less so as history grows.
        # A stratum of its own keeps calibration from carrying the widening those totals
        # needed over to the forward ones, which are honest raw
        # (docs/findings/2026-11-calibration.md).
        regime = "" if forward else ",short_history"
        start = snap.as_of - timedelta(days=h - 1)
        spend = (
            snap.totals("campaign", date_from=start, date_to=snap.as_of)
            .groupby(["platform", "account_key", "entity_key"])["spend"]
            .sum(min_count=1)
        )
        by_campaign: dict[Entity, list[Finding]] = {}
        for f in days:
            by_campaign.setdefault(f.subject.entity, []).append(f)
        findings = []
        for entity, group in by_campaign.items():
            cost = spend.get((entity.platform, entity.account_key, entity.key))
            findings += self._findings(
                entity, group, rho, h, 0.0 if cost is None or pd.isna(cost) else float(cost), regime
            )
        return findings

    def _findings(
        self, entity: Entity, days: list[Finding], rho: float, h: int, spend: float, regime: str
    ) -> list[Finding]:
        point = np.array([f.value.point for f in days])
        sd = np.log((np.array([f.value.hi for f in days]) + 0.5) / (point + 0.5)) / Z80
        s = (point + 0.5) * sd  # each day's spread in conversions
        total = float(point.sum())

        def base(name: str) -> float:
            return math.fsum(
                f.commitment.baselines[name]  # type: ignore[union-attr]
                for f in days
            )

        seen = base("naive")
        # Var(sum) with one correlation between any two days: (1 - rho) sum s^2 + rho (sum s)^2
        lo, hi = _log_interval(
            total, seen, (1 - rho) * float((s**2).sum()) + rho * float(s.sum()) ** 2
        )
        alone_lo, alone_hi = _log_interval(total, seen, float((s**2).sum()))
        t0 = min(f.evidence.date_from for f in days)
        t1 = max(f.evidence.date_to for f in days)
        target = Target(t0, t1, t1 + timedelta(days=h))
        flags = {Flag.IMMATURE} | ({Flag.NO_OWN_CURVE} & set().union(*(f.flags for f in days)))
        steps = (
            Step("total.days", {"days": len(days), "seen": seen, "point": total, "horizon": h}),
            Step("total.together", {"rho": rho, "alone_lo": alone_lo, "alone_hi": alone_hi}),
        )
        evidence = Evidence(
            len(days),
            seen,
            t0,
            t1,
            tuple(sorted({u for f in days for u in f.evidence.upload_ids})),
            steps,
        )
        subject = Subject(entity, Segment(TOTAL))
        out = [
            Finding(
                subject=subject,
                metric=Metric.CONVERSIONS,
                value=Interval(total, lo, hi, self.delay.interval_level),
                evidence=evidence,
                flags=frozenset(flags),
                commitment=Commitment(
                    target,
                    {
                        "naive": seen,
                        "pooled_curve": base("pooled_curve"),
                        "own_curve": base("own_curve"),
                    },
                    f"conversions{regime}",
                    total,
                ),
            )
        ]
        # Cost per conversion is unbounded until a conversion has been seen.
        if spend > 0 and seen >= 1:
            cost = Step(
                "total.cost",
                {"spend": spend, "cpa_now": spend / seen, "cpa_forecast": spend / total},
            )
            out.append(
                Finding(
                    subject=subject,
                    metric=Metric.CPA,
                    # A total that ends at what was seen lands exactly on spend / lo, and the
                    # scorer's ratio of sums can round just past it, so the bounds give 1e-9.
                    value=Interval(
                        spend / total,
                        spend / hi * (1 - 1e-9),
                        spend / lo * (1 + 1e-9),
                        self.delay.interval_level,
                    ),
                    evidence=replace(evidence, steps=(*steps, cost)),
                    flags=frozenset(flags),
                    commitment=Commitment(
                        target, {"naive": spend / seen}, f"cost_per_conversion{regime}", total
                    ),
                )
            )
        return out


def _log_interval(point: float, floor: float, var: float) -> tuple[float, float]:
    """Central 80% range of a count with this variance, log-normal in count + 0.5, never
    below what is already seen."""
    centre, sd = math.log(point + 0.5), math.sqrt(var) / (point + 0.5)
    return (
        max(floor, math.exp(centre - Z80 * sd) - 0.5),
        max(math.exp(centre + Z80 * sd) - 0.5, point),
    )


#: Two delay horizons by default: an early number that is scored from day 8, and the
#: 30-day number (all of Criteo's attributed conversions), scored from day 31.
EARLY_HORIZON_DAYS = 7
FINAL_HORIZON_DAYS = 30


def horizon_name(days: int) -> str:
    """How `run`, `explain` and `capabilities` name a delay horizon. Shorter than the final
    horizon is "early". The product word for the final number is not decided, so it is
    named by its length: a placeholder (docs/findings/2026-11-two-horizons.md)."""
    return "early" if days < FINAL_HORIZON_DAYS else f"{days}-day"


#: The one list of analyses.
ANALYSES: tuple[Analysis, ...] = (
    DefaultSegmentRanking(Metric.CTR),
    DefaultSegmentRanking(Metric.CVR),
    DelayForecast(horizon_days=EARLY_HORIZON_DAYS),
    DelayForecast(horizon_days=FINAL_HORIZON_DAYS),
    CampaignTotal(delay=DelayForecast(horizon_days=EARLY_HORIZON_DAYS)),
)
