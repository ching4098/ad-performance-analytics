from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import TYPE_CHECKING, Literal

import numpy as np

from ._capability import Z80, DataProfile, Requirement, Scope
from ._delay import _SERIES, DelayForecast, _delay_history, _delay_point, _matured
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

if TYPE_CHECKING:
    import pandas as pd


def _window_correlation(raw: pd.DataFrame, h: int, shrink: float) -> tuple[float, bool]:
    import pandas as pd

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
    delay: DelayForecast = DelayForecast()  # noqa: RUF009
    together: Literal["learned", "independent"] = "learned"

    title = "Each campaign's recent conversions once late ones arrive"

    @property
    def key(self) -> AnalysisKey:
        alone = ",together=independent" if self.together == "independent" else ""
        return AnalysisKey("campaign_total", 4, f"horizon={self.delay.horizon_days}{alone}")

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return self.delay.requires

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return self.delay.scopes(prof)

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        import pandas as pd

        days = [f for f in snap.findings(self.delay, scope) if f.commitment]
        if not days:
            return []
        h = self.delay.horizon_days
        rho, forward = (
            (0.0, True)
            if self.together == "independent" or all(Flag.FINAL in f.flags for f in days)
            else _window_correlation(
                snap.restatements("campaign", max_age_days=2 * h), h, self.delay.shrink
            )
        )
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
        day_spread = (point + 0.5) * sd
        total = float(point.sum())

        def base(name: str) -> float:
            return math.fsum(
                f.commitment.baselines[name]  # type: ignore[union-attr]
                for f in days
            )

        seen = base("naive")
        final = all(Flag.FINAL in f.flags for f in days)
        lo, hi = (
            (total, total)
            if final
            else _log_interval(
                total,
                seen,
                (1 - rho) * float((day_spread**2).sum()) + rho * float(day_spread.sum()) ** 2,
            )
        )
        alone_lo, alone_hi = _log_interval(total, seen, float((day_spread**2).sum()))
        t0 = min(f.evidence.date_from for f in days)
        t1 = max(f.evidence.date_to for f in days)
        target = Target(t0, t1, t1 + timedelta(days=h))
        flags = {Flag.FINAL} if final else {Flag.IMMATURE}
        flags |= {Flag.NO_OWN_CURVE} & set().union(*(f.flags for f in days))
        regime = ",final" if final else regime
        steps = (
            (Step("total.final", {"days": len(days), "seen": seen}),)
            if final
            else (
                Step("total.days", {"days": len(days), "seen": seen, "point": total, "horizon": h}),
                Step("total.together", {"rho": rho, "alone_lo": alone_lo, "alone_hi": alone_hi}),
            )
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
        counts = Interval(total, lo, hi, self.delay.interval_level).whole()
        out = [
            Finding(
                subject=subject,
                metric=Metric.CONVERSIONS,
                value=counts,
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
        if spend > 0 and seen >= 1:
            cost = (
                Step("total.final_cost", {"spend": spend, "cpa": spend / seen})
                if final
                else Step(
                    "total.cost",
                    {"spend": spend, "cpa_now": spend / seen, "cpa_forecast": spend / total},
                )
            )
            out.append(
                Finding(
                    subject=subject,
                    metric=Metric.CPA,
                    value=Interval(
                        spend / total,
                        spend / counts.hi,
                        spend / counts.lo,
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
    centre, sd = math.log(point + 0.5), math.sqrt(var) / (point + 0.5)
    return (
        max(floor, math.exp(centre - Z80 * sd) - 0.5),
        max(math.exp(centre + Z80 * sd) - 0.5, point),
    )
