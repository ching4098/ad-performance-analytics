"""Segment ranking: the segments inside each campaign, ranked on a rate, with a forecast
of each cell's next week so the answers get scored.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import timedelta
from statistics import NormalDist

import numpy as np
import pandas as pd

from ._capability import (
    Z80,
    CutProfile,
    DataProfile,
    Requirement,
    Scope,
    _upload_ids,
    has,
    min_events,
    min_segments,
    segmented,
)
from ._delay import _pooled_share_by_age
from ._ledger import Snapshot
from ._types import (
    TOTAL,
    AnalysisKey,
    Commitment,
    Entity,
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


def _paired(cells: pd.DataFrame, newer: pd.Series) -> pd.DataFrame:
    """Per cell with exposure on both sides: events and exposure in the older days (n1, d1)
    and the newer (n2, d2), the pooled rate p, the binomial variance of the difference of
    the two rates, and the weight that makes the sum a precision-weighted mean."""
    keys = ["entity_key", "segment"]
    sides = cells.assign(newer=newer).pivot_table(
        index=keys, columns="newer", values=["n", "d"], aggfunc="sum"
    )
    if sides.shape[1] < 4:
        return pd.DataFrame(columns=["n1", "d1", "n2", "d2", "p", "binom", "w"])
    j = pd.DataFrame(
        {
            name: sides[(c, h)]
            for name, (c, h) in {
                "n1": ("n", False),
                "d1": ("d", False),
                "n2": ("n", True),
                "d2": ("d", True),
            }.items()
        }
    ).dropna()
    j = j[(j["d1"] > 0) & (j["d2"] > 0)]
    p = ((j["n1"] + j["n2"]) / (j["d1"] + j["d2"])).clip(1e-9, 1 - 1e-9)
    return j.assign(
        p=p,
        binom=p * (1 - p) * (1 / j["d1"] + 1 / j["d2"]),
        w=j["d1"] * j["d2"] / (j["d1"] + j["d2"]),
    )


def _dispersion(cells: pd.DataFrame) -> float:
    """How many times binomial noise a cell's count varies by: each cell's alternate days
    against each other, so drift between periods cancels. At least 1. Impressions of one
    user are not independent trials: on Criteo clicks vary by about 1.2 times binomial."""
    alternate = (cells["date"] - cells["date"].min()).dt.days % 2 == 1
    j = _paired(cells, alternate)
    j = j[j["n1"] + j["n2"] > 0]
    if j.empty:
        return 1.0
    ratio = (j["n1"] / j["d1"] - j["n2"] / j["d2"]) ** 2 / j["binom"]
    return max(float(np.median(ratio)) / _MEDIAN_CHI2_1, 1.0)


def _relative_drift(cells: pd.DataFrame, forecast_days: int, dispersion: float) -> float:
    """Variance of a cell's rate over the next `forecast_days` days around its rate over the
    window, relative to the rate squared, beyond `dispersion` times binomial noise.

    Measured the way the forecast is made: the window's last `forecast_days` days (half the
    window while it is shorter) against the days before. The older measure, the window's
    first half against its second, halved, was about half of this on Criteo.
    """
    first, last = cells["date"].min(), cells["date"].max()
    span = (last - first).days + 1
    k = min(forecast_days, span // 2)
    if k == 0:
        return 0.0
    j = _paired(cells, cells["date"] > last - pd.Timedelta(days=k))
    scale = float((j["w"] * j["p"] ** 2).sum())
    if not scale:
        return 0.0
    diff2 = (j["n1"] / j["d1"] - j["n2"] / j["d2"]) ** 2
    excess = float((j["w"] * (diff2 - dispersion * j["binom"])).sum()) / scale
    return max(excess, 0.0)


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


#: Conversions a cell needs before its cost per conversion is shown. Measured on Criteo:
#: under 40, a 28-day cost per conversion has a relative standard error above 20%
#: (docs/findings/2026-11-segment-defaults.md). A rate needs 30 events.
CPA_MIN_CONVERSIONS = 40.0
RATE_MIN_EVENTS = 30.0
_MEDIAN_CHI2_1 = NormalDist().inv_cdf(0.75) ** 2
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
            "segment_ranking", 4, f"metric={self.metric.name.lower()},window={self.window_days}"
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
        dispersion = _dispersion(cells)
        drift = _relative_drift(cells, self.forecast_days, dispersion)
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
        # Late conversions settle `immature_days` after the week; clicks are final at once.
        late = self.immature_days if events == "conversions" else 0
        target = Target(
            snap.as_of + timedelta(days=1),
            snap.as_of + timedelta(days=self.forecast_days),
            snap.as_of + timedelta(days=self.forecast_days + late),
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
            # Counts `dispersion` times noisier than binomial carry the information of that
            # many times fewer independent trials, in the window and in the week ahead.
            fa, fb = _with_drift(r.a / dispersion, r.b / dispersion, drift)
            effective = max(round(trials / dispersion), 1)
            if cost:
                f_lo, f_hi = _gamma_poisson_interval(fa, fb, effective, self.interval_level)
                # A week with no conversion has no cost per conversion and is never scored.
                f_lo, f_hi = max(f_lo, 1), max(f_hi, 1)
            else:
                f_lo, f_hi = _beta_binomial_interval(fa, fb, effective, self.interval_level)
            ends = sorted(shown(c / effective) for c in (f_lo, f_hi))
            ahead = (
                Step(
                    "ranking.drift",
                    {"relative_sd": math.sqrt(drift), "dispersion": dispersion},
                ),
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
