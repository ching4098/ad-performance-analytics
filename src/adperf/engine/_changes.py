"""What moved between two windows of days, and whether it is more than normal variation.

Every campaign-day is read as conversions by day h after delivery (the early delay
horizon): the version uploaded at that age once the day has matured, the delay forecast
while it has not. Both windows are compared on that footing, so a week still missing late
conversions does not read as a drop. A change is "a real shift" when it falls outside the
campaign's normal variation, "too early" when late conversions could still decide it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import NormalDist
from typing import Literal

import numpy as np
import pandas as pd

from ._analyses import (
    Z80,
    DataProfile,
    DelayForecast,
    Requirement,
    Scope,
    _log_interval,
    _upload_ids,
    _window_correlation,
    has,
    profile,
)
from ._ledger import Snapshot
from ._types import (
    TOTAL,
    AnalysisKey,
    Breakdown,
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

Call = Literal["shift", "steady", "too_early"]
#: A change is a real shift outside the central 90% of normal variation: about one
#: steady campaign in ten is flagged by chance.
LEVEL = 0.9
Z_FLAG = NormalDist().inv_cdf(0.5 + LEVEL / 2)
_KEY = ["platform", "account_key", "entity_key"]


def spans(days: int) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> str | None:
        have = (prof.as_of - prof.date_min).days + 1 if prof.date_min else 0
        if have >= days:
            return None
        return f"Needs {days} days of data to compare two windows; the uploads cover {have}."

    return Requirement(f"spans({days})", check)


def _by_day(
    snap: Snapshot, delay: DelayForecast, date_from: date, date_to: date
) -> tuple[pd.DataFrame, float]:
    """One row per campaign-day: `value` is conversions by day h, `seen` what has arrived,
    `s` the delay forecast's spread in conversions (0 once matured), `unknown` a young day
    the engine cannot forecast yet. Also the correlation of one campaign's day errors."""
    h = delay.horizon_days
    days = snap.totals("campaign", date_from=date_from, date_to=date_to)
    if days.empty:
        return days, 0.0
    hist = snap.restatements("campaign", max_age_days=2 * h)
    days["seen"] = days["conversions"].fillna(0.0)
    days["clicks"] = days["clicks"].fillna(0.0)
    days["age"] = (pd.Timestamp(snap.as_of) - days["date"]).dt.days
    days["s"] = 0.0
    matured = days["age"] >= h
    days["value"] = days["seen"]
    if not hist.empty:
        wide = hist.pivot_table(
            index=[*_KEY, "date"], columns="age_days", values="conversions", aggfunc="sum"
        ).reindex(columns=range(2 * h + 1))
        at_h = wide.loc[:, h:].bfill(axis=1)[h].rename("at_h")
        days = days.join(at_h, on=[*_KEY, "date"])
        days.loc[matured, "value"] = days.loc[matured, "at_h"].fillna(days["seen"])
    young = ~matured & ((days["seen"] > 0) | (days["clicks"] > 0))
    days["unknown"] = young
    rho = 0.0
    prof = profile(snap) if young.any() else None
    if prof and not any(r.check(prof, Scope(TOTAL, "campaign")) for r in delay.requires):
        fc = pd.DataFrame(
            [
                {
                    "platform": f.subject.entity.platform,
                    "account_key": f.subject.entity.account_key,
                    "entity_key": f.subject.entity.key,
                    "date": pd.Timestamp(f.evidence.date_from),
                    "point": f.value.point,
                    "fs": (f.value.point + 0.5)
                    * math.log((f.value.hi + 0.5) / (f.value.point + 0.5))
                    / Z80,
                }
                for f in delay.run(snap, Scope(TOTAL, "campaign"))
            ]
        )
        if not fc.empty:
            days = days.merge(fc, on=[*_KEY, "date"], how="left")
            got = young & days["point"].notna()
            days.loc[got, "value"] = days.loc[got, "point"]
            days.loc[got, "s"] = days.loc[got, "fs"]
            days.loc[got, "unknown"] = False
            rho, _forward = _window_correlation(hist, h, delay.shrink)
    return days, rho


def _fit_excess(a: np.ndarray, b: np.ndarray, c: np.ndarray, q: float) -> float:
    """The smallest x >= 0 with median(a / (b + x c)) <= q: the extra variance that puts
    half of history inside its own spread, as a right spread would. A median, so the few
    real shifts in history do not count as normal variation."""
    if len(a) == 0:
        return math.nan
    if np.median(a / b) <= q:
        return 0.0
    lo, hi = 0.0, float(np.max(a / (q * c)))
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if np.median(a / (b + mid * c)) <= q else (mid, hi)
    return hi


def _chi2_median(k: int) -> float:
    if k == 1:
        return NormalDist().inv_cdf(0.75) ** 2
    return k * (1 - 2 / (9 * k)) ** 3  # Wilson-Hilferty


def _week_drift(wide: pd.DataFrame, n: int) -> tuple[float, float, int]:
    """Variance of log(window / window before) beyond Poisson noise, from every pair of
    adjacent n-day windows in matured history (campaigns x days, `wide`): (normal
    variation, a median fit that leaves real shifts out; all variation, a mean that keeps
    them, which a forecast of the next window must allow for; pairs)."""
    if wide.shape[1] < 2 * n:
        return math.nan, math.nan, 0
    sums = wide.T.rolling(n).sum().T.to_numpy()
    cur, prev = sums[:, 2 * n - 1 :], sums[:, n - 1 : -n]
    ok = (cur + prev) >= 20
    cur, prev = cur[ok], prev[ok]
    if not len(cur):
        return math.nan, math.nan, 0
    b = 2 / ((cur + prev) / 2 + 0.5)
    a = np.log((cur + 0.5) / (prev + 0.5)) ** 2
    normal = _fit_excess(a, b, np.ones_like(a), _chi2_median(1))
    return normal, max(float(np.mean(a - b)), normal), int(ok.sum())


def _day_dispersion(wide: pd.DataFrame, n: int) -> float:
    """phi in Var(day) = m + phi m^2: how much a campaign's days scatter around their
    window's mean beyond Poisson noise, from matured n-day windows."""
    x = wide.to_numpy()
    parts = []
    for end in range(x.shape[1], n - 1, -n):
        w = x[:, end - n : end]
        m = w.mean(axis=1)
        keep = m >= 2
        parts.append((((w - m[:, None]) ** 2).sum(axis=1)[keep], m[keep]))
    if not parts or n < 2:
        return 0.0
    ss = np.concatenate([p[0] for p in parts])
    m = np.concatenate([p[1] for p in parts])
    k = n - 1
    phi = _fit_excess(ss, k * m, k * m**2, _chi2_median(k) / k)  # SS / (k var) ~ chi2_k / k
    return 0.0 if math.isnan(phi) else phi


def _shrunk(delta: np.ndarray, var: np.ndarray) -> np.ndarray:
    """A contribution pulled toward zero by its own noise: none of it survives when the
    move is within one noise standard deviation."""
    d2 = np.maximum(delta**2, 1e-12)
    return delta * np.clip(1 - var / d2, 0.0, 1.0)


def _z(prev: float, cur: float, rel: float) -> tuple[float, float]:
    """(z, null sd) of log(cur / prev): Poisson noise at the pair's mean plus `rel`."""
    m = (prev + cur) / 2
    sd = math.sqrt(2 / (m + 0.5) + rel)
    return math.log((cur + 0.5) / (prev + 0.5)) / sd, sd


def _call(z: float) -> Call:
    return "shift" if abs(z) > Z_FLAG else "steady"


def _date(text: object) -> date:
    return date.fromisoformat(str(text))


@dataclass(frozen=True)
class ChangeDetection:
    """Each campaign's conversions over the last `window_days` days against the
    `window_days` before, whether the change is a real shift, and where it came from.

    Both windows count conversions by day h after delivery, delay-corrected where days are
    young. Normal variation is learned from matured history: `noise="week"` from how much
    adjacent windows usually differ, `noise="day"` from how much days scatter within one.
    With `lag_days=0` it also forecasts the next window, so the call is scored: a real
    shift should hold.
    """

    window_days: int = 7
    lag_days: int = 0
    #: "day" by the replays: it detects traffic-confirmed shifts the "week" model misses,
    #: at a placebo false-alarm rate under 10% (docs/findings/2026-11-change-detection.md)
    noise: Literal["week", "day"] = "day"
    delay: DelayForecast = field(default_factory=DelayForecast)  # the early horizon
    history_days: int = 91

    title = "What changed against the window before, and whether it is real"

    @property
    def key(self) -> AnalysisKey:
        lag = f",lag={self.lag_days}" if self.lag_days else ""
        return AnalysisKey(
            "change",
            1,
            f"window={self.window_days}{lag},noise={self.noise},horizon={self.delay.horizon_days}",
        )

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (has("conversions"), spans(2 * self.window_days + self.lag_days))

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return [Scope(TOTAL, "campaign")]

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        n, h = self.window_days, self.delay.horizon_days
        cur_to = snap.as_of - timedelta(days=self.lag_days)
        cur_from = cur_to - timedelta(days=n - 1)
        prev_from = cur_from - timedelta(days=n)
        days, rho = _by_day(snap, self.delay, prev_from - timedelta(days=self.history_days), cur_to)
        if days.empty:
            return []
        history = days[(days["date"] < pd.Timestamp(cur_from)) & (days["age"] >= h)]
        wide = history.pivot_table(index=_KEY, columns="date", values="value", aggfunc="sum")
        wide = wide.reindex(columns=sorted(history["date"].unique())).fillna(0.0)
        phi = _day_dispersion(wide, n)
        drift, spread, pairs = _week_drift(wide, n)
        model = self.noise if self.noise == "day" or not math.isnan(drift) else "day"
        rel = drift if model == "week" else 2 * phi / n
        ahead = rel if math.isnan(spread) else spread

        now = days[days["date"] >= pd.Timestamp(prev_from)].copy()
        now["cur"] = now["date"] >= pd.Timestamp(cur_from)
        now["offset"] = (now["date"] - pd.Timestamp(prev_from)).dt.days % n
        segments = self._segments(snap, now, prev_from, cur_to)
        findings = []
        for key, g in now.groupby(_KEY):
            if not (g["value"].sum() > 0 or g["unknown"].any()):
                continue
            findings += self._findings(
                key,
                g,
                segments.get(key, {}),
                rho,
                phi,
                rel,
                ahead,
                model,
                pairs,
                (prev_from, cur_from, cur_to),
            )
        return findings

    def _segments(
        self, snap: Snapshot, now: pd.DataFrame, date_from: date, date_to: date
    ) -> dict[tuple, dict[Breakdown, pd.DataFrame]]:
        """Per campaign and breakdown: each segment's share of every day's value, from what
        has arrived in the segment (its clicks when nothing has)."""
        out: dict[tuple, dict[Breakdown, pd.DataFrame]] = {}
        for bd in snap.breakdowns():
            if not bd.dims:
                continue
            cells = snap.cells(bd, "campaign", date_from=date_from, date_to=date_to)
            if cells.empty:
                continue
            cells["conversions"] = cells["conversions"].fillna(0.0)
            cells["clicks"] = cells["clicks"].fillna(0.0)
            day = cells.groupby([*_KEY, "date"])[["conversions", "clicks"]].transform("sum")
            share = np.where(
                day["conversions"] > 0,
                cells["conversions"] / day["conversions"].where(day["conversions"] > 0, 1.0),
                cells["clicks"] / day["clicks"].where(day["clicks"] > 0, 1.0),
            )
            cells = cells.assign(share=share).merge(
                now[[*_KEY, "date", "value", "s", "cur"]], on=[*_KEY, "date"]
            )
            cells["value"] = cells["value"] * cells["share"]
            cells["s"] = cells["s"] * cells["share"]
            for key, g in cells.groupby(_KEY):
                out.setdefault(key, {})[bd] = g
        return out

    def _findings(
        self,
        key: tuple,
        g: pd.DataFrame,
        segments: dict[Breakdown, pd.DataFrame],
        rho: float,
        phi: float,
        rel: float,
        ahead: float,
        model: str,
        pairs: int,
        dates: tuple[date, date, date],
    ) -> list[Finding]:
        n, h = self.window_days, self.delay.horizon_days
        prev_from, cur_from, cur_to = dates
        windows = {}
        for is_cur, w in ((False, g[~g["cur"]]), (True, g[g["cur"]])):
            s = w["s"].to_numpy()
            var = (1 - rho) * float((s**2).sum()) + rho * float(s.sum()) ** 2
            total, seen = float(w["value"].sum()), float(w["seen"].sum())
            lo, hi = _log_interval(total, seen, var) if var > 0 else (total, total)
            windows[is_cur] = (
                total,
                lo,
                hi,
                seen,
                var,
                bool(w["unknown"].any()),
                float(w["clicks"].sum()),
            )
        prev, p_lo, p_hi, _, _, p_unknown, p_clicks = windows[False]
        cur, c_lo, c_hi, seen, c_var, c_unknown, c_clicks = windows[True]
        z, sd = _z(prev, cur, rel)
        call: Call
        if p_unknown or c_unknown:
            call = "too_early"
        else:
            call = _call(z)
            if _call(_z(p_hi, c_lo, rel)[0]) != _call(_z(p_lo, c_hi, rel)[0]):
                call = "too_early"
        young = g[g["s"] > 0]["date"]
        check_on = (max(young) + pd.Timedelta(days=h)).date() if len(young) else cur_to
        steps = [
            Step(
                "change.total",
                {
                    "prev": prev,
                    "cur": cur,
                    "seen": seen,
                    "lo": c_lo,
                    "hi": c_hi,
                    "prev_from": prev_from.isoformat(),
                    "cur_from": cur_from.isoformat(),
                    "cur_to": cur_to.isoformat(),
                    "horizon": h,
                    "clicks_prev": p_clicks,
                    "clicks_cur": c_clicks,
                },
            ),
            Step(
                "change.noise",
                {
                    "model": model,
                    "range": math.exp(Z_FLAG * sd) - 1,
                    "z": z,
                    "rel": rel,
                    "pairs": pairs if model == "week" else 0,
                    "phi": phi,
                },
            ),
            Step("change.call", {"call": call, "check_on": check_on.isoformat()}),
        ]
        sign = 1.0 if cur >= prev else -1.0
        by_day = g.groupby(["offset", "cur"])[["value", "s"]].sum().unstack("cur").fillna(0.0)
        if (True in by_day["value"]) and (False in by_day["value"]):
            p_d, c_d = by_day["value"][False].to_numpy(), by_day["value"][True].to_numpy()
            v = p_d + c_d + phi * (p_d**2 + c_d**2) + by_day["s"][True].to_numpy() ** 2
            part = _shrunk(c_d - p_d, v) * sign
            i = int(np.argmax(part))
            # One day is named only when it holds a third of the change; otherwise the
            # move is spread over the window and naming a day would mislead.
            if part[i] > 0 and part[i] >= abs(cur - prev) / 3:
                steps.append(
                    Step(
                        "change.day",
                        {
                            "day": (cur_from + timedelta(days=int(by_day.index[i]))).isoformat(),
                            "prev": float(p_d[i]),
                            "cur": float(c_d[i]),
                            "part": float(part[i] * sign),
                            "of": cur - prev,
                        },
                    )
                )
        for bd, cells in segments.items():
            seg = (
                cells.groupby(["segment", "cur"])["value"]
                .sum()
                .unstack("cur")
                .reindex(columns=[False, True])
                .fillna(0.0)
            )
            s_var = cells[cells["cur"]].groupby("segment")["s"].sum().reindex(seg.index)
            p_s, c_s = seg[False].to_numpy(), seg[True].to_numpy()
            m = (p_s + c_s) / 2
            v = p_s + c_s + rel * m**2 + s_var.fillna(0.0).to_numpy() ** 2
            part = _shrunk(c_s - p_s, v) * sign
            i = int(np.argmax(part))
            if part[i] > 0:
                steps.append(
                    Step(
                        "change.segment",
                        {
                            "segment": Segment.parse(bd, str(seg.index[i])).label(),
                            "key": str(seg.index[i]),
                            "breakdown": bd.key,
                            "prev": float(p_s[i]),
                            "cur": float(c_s[i]),
                            "part": float(part[i] * sign),
                            "of": cur - prev,
                        },
                    )
                )

        entity = Entity(
            key[0],
            key[1],
            "campaign",
            key[2],
            str(g["entity_name"].dropna().max()) if g["entity_name"].notna().any() else "",
        )
        subject = Subject(entity, Segment(TOTAL))
        flags = frozenset({Flag.IMMATURE}) if (g["cur"] & (g["age"] < h)).any() else frozenset()
        evidence = Evidence(
            len(g), cur, prev_from, cur_to, _upload_ids(g["upload_ids"]), tuple(steps)
        )
        out = [
            Finding(
                subject=subject,
                metric=Metric.CONVERSIONS,
                value=Interval(cur, c_lo, c_hi, 0.8),
                evidence=evidence,
                flags=flags,
            )
        ]
        if self.lag_days or c_unknown:
            return out  # a lagged window's next one is partly known; an unknown has no level
        # The scored claim: the next window lands near this one. Scored by call, so the
        # track record shows whether real shifts hold (and beat the window before).
        point = cur
        f_sd = math.sqrt(1 / (point + 0.5) + ahead + c_var / (cur + 0.5) ** 2)
        centre = math.log(point + 0.5)
        lo = max(0.0, math.exp(centre - Z80 * f_sd) - 0.5)
        hi = math.exp(centre + Z80 * f_sd) - 0.5
        nxt = Step("change.next", {"point": point, "days": n, "call": call})
        out.append(
            Finding(
                subject=subject,
                metric=Metric.CONVERSIONS,
                value=Interval(point, lo, hi, 0.8),
                evidence=Evidence(
                    len(g), cur, prev_from, cur_to, evidence.upload_ids, (*steps, nxt)
                ),
                flags=flags,
                commitment=Commitment(
                    Target(
                        cur_to + timedelta(days=1),
                        cur_to + timedelta(days=n),
                        cur_to + timedelta(days=n + h),
                    ),
                    {"naive": seen, "before": prev},
                    call,
                    point,
                ),
            )
        )
        return out


def summarise(findings: list[Finding]) -> tuple[float, float, float, list[tuple[Entity, float]]]:
    """The total over campaigns: (before, now, still to arrive, the campaigns that moved it
    beyond noise with their part of the change, largest first)."""
    if not findings:
        return 0.0, 0.0, 0.0, []
    v = [{s.code: s.values for s in f.evidence.steps} for f in findings]
    prev = np.array([float(x["change.total"]["prev"]) for x in v])
    cur = np.array([float(x["change.total"]["cur"]) for x in v])
    seen = np.array([float(x["change.total"]["seen"]) for x in v])
    rel = np.array([float(x["change.noise"]["rel"]) for x in v])
    spread = np.array([(f.value.hi - f.value.lo) / (2 * Z80) for f in findings])
    m = (prev + cur) / 2
    sign = 1.0 if cur.sum() >= prev.sum() else -1.0
    part = _shrunk(cur - prev, prev + cur + rel * m**2 + spread**2) * sign
    order = [i for i in np.argsort(-part) if part[i] > 0]
    return (
        float(prev.sum()),
        float(cur.sum()),
        float((cur - seen).sum()),
        [(findings[i].subject.entity, float(part[i] * sign)) for i in order],
    )


def moved(finding: Finding) -> float:
    t = next(s.values for s in finding.evidence.steps if s.code == "change.total")
    return float(t["cur"]) - float(t["prev"])


def call_of(finding: Finding) -> Call:
    call = next(s.values["call"] for s in finding.evidence.steps if s.code == "change.call")
    if call not in ("shift", "steady", "too_early"):
        raise ValueError(f"unknown change call {call!r}")
    return call  # type: ignore[return-value]


def path(finding: Finding) -> tuple[str, ...]:
    """The steps below a campaign's change: the day and the segments that moved it."""
    return tuple(
        STEP_TEMPLATES[s.code](s.values)
        for s in finding.evidence.steps
        if s.code in ("change.day", "change.segment")
    )


def change_pct(prev: float, cur: float) -> str:
    if prev == 0:
        return "new"
    x = cur / prev - 1
    return "no change" if abs(x) < 0.005 else f"{x:+.0%}"


def headline(finding: Finding) -> str:
    """One sentence for a change answer or its next-window forecast."""
    v = {s.code: s.values for s in finding.evidence.steps}
    t, noise, call = v["change.total"], v["change.noise"], v["change.call"]
    who = finding.subject.entity.label()
    prev, cur = float(t["prev"]), float(t["cur"])
    days = (_date(t["cur_to"]) - _date(t["cur_from"])).days + 1
    if finding.commitment:
        c = finding.commitment
        why = "if the shift holds" if call["call"] == "shift" else "if the level holds"
        return (
            f"{who}, {c.target.date_from:%d %b} to {c.target.date_to:%d %b}: about "
            f"{finding.value.point:,.0f} conversions by day {t['horizon']} {why} "
            f"(80% range {finding.value.lo:,.0f} to {finding.value.hi:,.0f})."
        )
    late = cur - float(t["seen"])
    head = (
        f"{who}, {_date(t['cur_from']):%d %b} to {_date(t['cur_to']):%d %b}: "
        f"{cur:,.0f} conversions by day {t['horizon']} against {prev:,.0f} in the {days} "
        f"days before ({change_pct(prev, cur)})"
    )
    head += f", {late:,.0f} of them still to arrive. " if late >= 0.5 else ". "
    rng = f"±{float(noise['range']):.0%}"
    if call["call"] == "shift":
        return head + f"A real shift: normal variation is {rng}."
    if call["call"] == "steady":
        return head + f"Within normal variation ({rng})."
    return head + (
        f"Too early to tell: late conversions could still decide it. Check again "
        f"on {_date(call['check_on']):%d %b}."
    )


STEP_TEMPLATES = {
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
            "a real shift should hold at the new level."
            if v["call"] == "shift"
            else "about this window's level."
        )
        + " This forecast is scored when they mature."
    ),
}
