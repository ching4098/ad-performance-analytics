"""The delay forecast: each campaign's conversions at the horizon for recent days, from
the delay curve learned on matured (re-uploaded) days.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

import numpy as np
import pandas as pd

from ._capability import (
    Z80,
    DataProfile,
    Requirement,
    Scope,
    has,
    restated_history,
)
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

#: Two delay horizons by default: an early number that is scored from day 8, and the
#: 30-day number (all of Criteo's attributed conversions), scored from day 31.
EARLY_HORIZON_DAYS = 7
FINAL_HORIZON_DAYS = 30


def horizon_name(days: int) -> str:
    """How `run`, `explain` and `capabilities` name a delay horizon. Shorter than the final
    horizon is "early". The product word for the final number is not decided, so it is
    named by its length: a placeholder (docs/findings/2026-11-two-horizons.md)."""
    return "early" if days < FINAL_HORIZON_DAYS else f"{days}-day"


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
