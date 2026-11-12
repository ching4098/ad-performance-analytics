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
from typing import Protocol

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
        by_age = {int(a): float(v) for a, v in restated.groupby("age_days")["conversions"].sum()
                  .items()}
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
        return ("Upload an export broken down by a segment (device, age, placement, ...); "
                "map the column with --dimension name=Header if it is not recognised.")

    return Requirement("segmented", check)


def min_entities(n: int) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        if cut.entities >= n:
            return None
        return f"Only {cut.entities} {scope.level}(s) in the export; at least {n} are needed."

    return Requirement(f"min_entities({n})", check)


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
        return (f"Upload the same date range again in a few days; the engine learns your "
                f"conversion delay from the change (needs dates re-uploaded {horizon_days}+ "
                f"days after delivery with {min_conversions:,.0f}+ conversions).")

    return Requirement(f"restated_history({horizon_days}, {min_conversions:g})", check)


# --------------------------------------------------------------------------- analyses


class Analysis(Protocol):
    """Declares what it needs and returns Findings. It does not read the warehouse, log
    predictions, apply calibration or write prose."""

    title: str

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
        index=keys, columns="newer", values=["n", "d"], aggfunc="sum")
    if halves.shape[1] < 4:
        return 0.0
    halves = halves.dropna()
    n1, d1, n2, d2 = (halves[(c, h)] for c, h in (("n", False), ("d", False),
                                                    ("n", True), ("d", True)))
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


def _pooled_share_by_age(snap: Snapshot, horizon: int) -> dict[int, float]:
    """Share of the conversions seen at `horizon` days that had arrived at each younger age,
    over all matured campaign-days. Empty until some day has been re-uploaded that late."""
    hist = snap.restatements("campaign", max_age_days=2 * horizon)
    if hist.empty:
        return {}
    wide = hist.pivot_table(index=["platform", "account_key", "entity_key", "date"],
                            columns="age_days", values="conversions",
                            aggfunc="sum").reindex(columns=range(2 * horizon + 1))
    final = wide.loc[:, horizon:].bfill(axis=1)[horizon]  # first version at or past it
    known = wide.ffill(axis=1)[final.notna()]
    final = final[final.notna()]
    if final.sum() < 100:
        return {}
    out = {}
    for a in range(horizon):
        ok = known[a].notna()
        out[a] = float(known[a][ok].sum() / max(final[ok].sum(), 1e-9))
    return out


@dataclass(frozen=True)
class SegmentRanking:
    """Rank entities inside each segment of one breakdown, with intervals, and forecast
    each cell's rate over the next `forecast_days`, so the answers get scored.

    The ranking interval is about the window's rate. The forecast is about the next week,
    so it also carries the drift between periods and the noise of a week's clicks.
    """

    metric: Metric = Metric.CVR
    window_days: int = 28
    thin_events: float = 30.0
    interval_level: float = 0.8
    immature_days: int = 7
    forecast_days: int = 7

    title = "Which ad is best in each segment"

    @property
    def key(self) -> AnalysisKey:
        return AnalysisKey(
            "segment_ranking", 2, f"metric={self.metric.name.lower()},window={self.window_days}"
        )

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (
            segmented(),
            has(self.metric.numerator, self.metric.denominator or "impressions"),
            min_entities(2),
            min_events(self.metric.numerator, 100.0),
        )

    def scopes(self, prof: DataProfile) -> list[Scope]:
        cuts = [Scope(c.breakdown, c.level) for c in prof.cuts if c.breakdown.dims]
        return cuts or [Scope(TOTAL, "campaign")]

    def _matured_share(self, snap: Snapshot, cells: pd.DataFrame) -> pd.Series:
        """Share of each day's eventual conversions that has usually arrived by now: 1 for
        matured days, and for every day when the numerator does not arrive late."""
        if self.metric.numerator != "conversions":
            return pd.Series(1.0, index=cells.index)
        age = (pd.Timestamp(snap.as_of) - cells["date"]).dt.days
        return age.map(_pooled_share_by_age(snap, self.immature_days)).fillna(1.0)

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        date_from = snap.as_of - timedelta(days=self.window_days - 1)
        cells = snap.cells(scope.breakdown, scope.level, date_from=date_from, date_to=snap.as_of)
        num, den = self.metric.numerator, self.metric.denominator or "impressions"
        cells = cells[cells[den].fillna(0) > 0].copy()
        if cells.empty:
            return []
        cells["n"] = cells[num].fillna(0.0)
        cells["d"] = cells[den] * self._matured_share(snap, cells)
        first = cells["date"].min()
        drift = _relative_drift(cells, first + (cells["date"].max() - first) / 2)
        span = (snap.as_of - max(date_from, first.date())).days + 1
        keys = ["platform", "account_key", "entity_key", "segment"]
        g = cells.groupby(keys, as_index=False).agg(
            n=("n", "sum"), d=("d", "sum"), clicks=(den, "sum"),
            entity_name=("entity_name", "max"), rows=("date", "count"),
            date_min=("date", "min"), date_max=("date", "max"),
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
        g["rank"] = g.groupby("segment")["point"].rank(ascending=False, method="first").astype(int)
        by_segment = g.groupby("segment")
        seg_rate = by_segment["n"].transform("sum") / by_segment["clicks"].transform("sum")
        immature = pd.Timestamp(snap.as_of - timedelta(days=self.immature_days))
        target = Target(snap.as_of + timedelta(days=1),
                        snap.as_of + timedelta(days=self.forecast_days),
                        snap.as_of + timedelta(days=self.forecast_days + self.immature_days))

        findings = []
        for r, segment_rate in zip(g.itertuples(), seg_rate, strict=True):
            thin = r.n < self.thin_events
            flags = {Flag.THIN} if thin else set()
            if r.date_max > immature:
                flags.add(Flag.IMMATURE)
            steps = [Step("ranking.cell", {"n": float(r.n), "d": float(r.clicks),
                                           "rate": float(r.n / r.clicks), "num": num,
                                           "den": den})]
            if r.d < r.clicks:
                steps.append(Step("ranking.matured", {"effective": float(r.d), "den": den}))
            steps += [Step("ranking.pooled", {"expected": float(r.expected), "k": k, "den": den}),
                      Step("ranking.shrunk", {"weight": float(r.d / (r.d + k))})]
            subject = Subject(
                Entity(r.platform, r.account_key, scope.level, r.entity_key, r.entity_name or ""),
                Segment.parse(scope.breakdown, r.segment),
            )
            evidence = Evidence(int(r.rows), float(r.n), r.date_min.date(), r.date_max.date(),
                                r.upload_ids, tuple(steps))
            findings.append(Finding(
                subject=subject, metric=self.metric,
                value=Interval(float(r.point), float(r.lo), float(r.hi), self.interval_level),
                evidence=evidence, flags=frozenset(flags), rank=int(r.rank),
            ))
            trials = round(r.clicks * self.forecast_days / span)
            if trials < 1:
                continue
            fa, fb = _with_drift(r.a, r.b, drift)
            f_lo, f_hi = _beta_binomial_interval(fa, fb, trials, self.interval_level)
            ahead = (Step("ranking.drift", {"relative_sd": math.sqrt(drift)}),
                     Step("ranking.forecast", {"days": self.forecast_days, "trials": trials,
                                               "den": den, "a": fa, "b": fb}))
            findings.append(Finding(
                subject=subject, metric=self.metric,
                value=Interval(float(r.point), min(f_lo / trials, float(r.point)),
                               max(f_hi / trials, float(r.point)), self.interval_level),
                evidence=replace(evidence, steps=(*evidence.steps, *ahead)),
                flags=frozenset(flags),
                commitment=Commitment(
                    target,
                    {"naive": float(r.n / r.clicks), "segment": float(segment_rate)},
                    "thin" if thin else "usable",
                ),
            ))
        return findings


@dataclass(frozen=True)
class DelayForecast:
    """Forecast each campaign's conversions at the horizon for recent days from the early
    count, using the campaign's own share-seen-by-age curve shrunk toward the pooled one.

    Only cells with at least one conversion seen are forecast: with nothing seen the
    curve has nothing to scale, and the naive count would be trivially right or wrong.
    """

    horizon_days: int = 7
    shrink: float = 50.0
    interval_level: float = 0.8

    title = "Where recent conversions will land once late ones arrive"

    @property
    def key(self) -> AnalysisKey:
        return AnalysisKey("delay_forecast", 1, f"horizon={self.horizon_days}")

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (has("conversions"), restated_history(self.horizon_days, 200.0))

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return [Scope(TOTAL, "campaign")]

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        h = self.horizon_days
        hist = snap.restatements("campaign", max_age_days=2 * h)
        series = ["platform", "account_key", "entity_key", "date"]
        wide = hist.pivot_table(index=series, columns="age_days", values="conversions",
                                aggfunc="sum").reindex(columns=range(2 * h + 1))
        known = wide.ffill(axis=1)  # value known at each age: the latest version so far
        final = wide.loc[:, h:].bfill(axis=1)[h]  # first version at or past the horizon
        matured = final.notna()
        m_known, m_final = known[matured], final[matured]
        by_campaign = [0, 1, 2]  # platform, account_key, entity_key

        pooled = {}
        own_share = {}
        spread = {}
        for a in range(h):
            seen = m_known[a]
            ok = seen.notna()
            pooled[a] = float(seen[ok].sum() / max(m_final[ok].sum(), 1e-9))
            sums = pd.DataFrame({"seen": seen[ok], "final": m_final[ok]}).groupby(
                level=by_campaign).sum()
            own_share[a] = ((sums["seen"] + self.shrink * pooled[a])
                            / (sums["final"] + self.shrink))
            big = ok & (m_final >= 20)
            fc = own_share[a].reindex(m_final[big].index.droplevel("date")).to_numpy()
            pred = seen[big].to_numpy() / np.maximum(fc, 1e-3)
            resid = np.log((m_final[big].to_numpy() + 0.5) / (pred + 0.5))
            spread[a] = float(resid.std()) if len(resid) >= 10 else 0.15
        own_final = m_final.groupby(level=by_campaign).sum()
        own_rows = m_final.groupby(level=by_campaign).count()

        start = snap.as_of - timedelta(days=h - 1)
        now = snap.totals("campaign", date_from=start, date_to=snap.as_of)
        findings = []
        for r in now.itertuples():
            seen = float(r.conversions or 0.0)
            if seen < 1:
                continue
            t = r.date.date()
            a = (snap.as_of - t).days
            ckey = (r.platform, r.account_key, r.entity_key)
            own = float(own_final.get(ckey, 0.0))
            share = float(own_share[a].get(ckey, pooled[a])) if own else pooled[a]
            share = max(share, 1e-3)
            point = seen / share
            sd = math.sqrt(spread[a] ** 2 + (point - seen) / (point + 0.5) ** 2)
            centre = math.log(point + 0.5)
            lo = max(seen, math.exp(centre - Z80 * sd) - 0.5)
            hi = math.exp(centre + Z80 * sd) - 0.5
            spend = 0.0 if pd.isna(r.spend) else float(r.spend)
            flags = {Flag.IMMATURE}
            if not own:
                flags.add(Flag.NO_OWN_CURVE)
            steps = (
                Step("delay.seen", {"seen": seen, "age": a}),
                Step("delay.share", {"share": share, "own_conversions": own,
                                     "pooled_share": pooled[a], "shrink": self.shrink}),
                Step("delay.forecast", {"point": point, "horizon": h}),
                Step("delay.cost", {"spend": spend, "cpa_now": spend / seen,
                                    "cpa_forecast": spend / point}),
            )
            findings.append(
                Finding(
                    subject=Subject(
                        Entity(r.platform, r.account_key, "campaign", r.entity_key,
                               r.entity_name or ""),
                        Segment(TOTAL),
                    ),
                    metric=Metric.CONVERSIONS,
                    value=Interval(point, lo, max(hi, point), self.interval_level),
                    evidence=Evidence(int(own_rows.get(ckey, 0)), own, t, t,
                                      tuple(r.upload_ids), steps),
                    flags=frozenset(flags),
                    commitment=Commitment(
                        Target(t, t, t + timedelta(days=h)),
                        {"naive": seen, "pooled_curve": seen / max(pooled[a], 1e-3)},
                        f"age={a}d",
                    ),
                )
            )
        return findings


#: The one list of analyses.
ANALYSES: tuple[Analysis, ...] = (SegmentRanking(), DelayForecast())
