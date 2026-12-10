from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import NormalDist
from typing import TYPE_CHECKING, Literal

import numpy as np

from ._capability import Z80, DataProfile, Requirement, Scope, _upload_ids, has, profile
from ._delay import DelayForecast
from ._ledger import Snapshot
from ._totals import _log_interval, _window_correlation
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
    Reason,
    Segment,
    Step,
    Subject,
    Target,
    Unmet,
)

if TYPE_CHECKING:
    import pandas as pd

Call = Literal["shift", "steady", "too_early"]
LEVEL = 0.9
Z_FLAG = NormalDist().inv_cdf(0.5 + LEVEL / 2)
_KEY = ["platform", "account_key", "entity_key"]
SEASON_FROM, SEASON_TO = (11, 15), (1, 7)
YEAR_IN_WEEKS = timedelta(days=364)
MIN_LAST_YEAR_COUNT = 20.0


def spans(days: int) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        have = (prof.as_of - prof.date_min).days + 1 if prof.date_min else 0
        return None if have >= days else Unmet(Reason.TOO_FEW_DAYS, {"have": have, "need": days})

    return Requirement(f"spans({days})", check)


def _total(values: np.ndarray) -> float:
    return float(np.nansum(values))


@dataclass(frozen=True)
class _Segments:
    names: np.ndarray
    previous: np.ndarray
    current: np.ndarray
    s_var: np.ndarray


@dataclass(frozen=True)
class _ByOffset:
    offsets: np.ndarray
    value_prev: np.ndarray
    value_cur: np.ndarray
    s_cur: np.ndarray


def _spans(index: pd.Index) -> dict[tuple, slice]:
    keys = list(index)
    out: dict[tuple, slice] = {}
    start = 0
    for stop in range(1, len(keys) + 1):
        if stop == len(keys) or keys[stop] != keys[start]:
            out[keys[start]] = slice(start, stop)
            start = stop
    return out


def _by_offset(now: pd.DataFrame) -> dict[tuple, _ByOffset]:
    wide = (
        now.groupby([*_KEY, "offset", "cur"])[["value", "s"]]
        .sum()
        .unstack("cur")
        .reindex(columns=[(m, flag) for m in ("value", "s") for flag in (False, True)])
        .fillna(0.0)
    )
    offsets = wide.index.get_level_values("offset").to_numpy()
    prev, cur = wide[("value", False)].to_numpy(), wide[("value", True)].to_numpy()
    s_cur = wide[("s", True)].to_numpy()
    return {
        key: _ByOffset(offsets[sl], prev[sl], cur[sl], s_cur[sl])
        for key, sl in _spans(wide.index.droplevel("offset")).items()
    }


def _by_day(
    snap: Snapshot, delay: DelayForecast, date_from: date, date_to: date
) -> tuple[pd.DataFrame, float]:
    import pandas as pd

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


def _known_by_day(days: pd.DataFrame) -> pd.DataFrame:
    by = days.groupby([*_KEY, "date"])
    value = by["value"].sum().where(~by["unknown"].any())
    wide = value.unstack("date").reindex(columns=sorted(days["date"].unique()))
    present = by.size().unstack("date").reindex(columns=wide.columns).notna()
    return wide.where(present, 0.0)


def _fit_excess(a: np.ndarray, b: np.ndarray, c: np.ndarray, q: float, share: float = 0.5) -> float:
    if len(a) == 0:
        return math.nan
    if np.quantile(a / b, share) <= q:
        return 0.0
    lo, hi = 0.0, float(np.max(a / (q * c)))
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if np.quantile(a / (b + mid * c), share) <= q else (mid, hi)
    return hi


def _chi2_median(k: int) -> float:
    if k == 1:
        return NormalDist().inv_cdf(0.75) ** 2
    wilson_hilferty = k * (1 - 2 / (9 * k)) ** 3
    return wilson_hilferty


def _pairs(wide: pd.DataFrame, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if wide.shape[1] < 2 * n:
        return np.empty(0), np.empty(0), np.empty(0)
    sums = wide.T.rolling(n).sum().T.to_numpy()
    cur, prev = sums[:, 2 * n - 1 :], sums[:, n - 1 : -n]
    ok = (cur + prev) >= 20
    cur, prev = cur[ok], prev[ok]
    m = (cur + prev) / 2
    return np.log((cur + 0.5) / (prev + 0.5)) ** 2, 2 / (m + 0.5), m


def _week_drift(wide: pd.DataFrame, n: int) -> tuple[float, int]:
    a, b, _ = _pairs(wide, n)
    return _fit_excess(a, b, np.ones_like(a), _chi2_median(1)), len(a)


_SPREAD_EDGES = (25.0, 100.0, 1000.0)
_MIN_PAIRS = 30


def _next_spread(wide: pd.DataFrame, n: int) -> Callable[[float], float] | None:
    a, b, m = _pairs(wide, n)
    if not len(a):
        return None
    band = np.searchsorted(_SPREAD_EDGES, m, side="right")
    pooled = _fit_excess(a, b, np.ones_like(a), Z80**2, share=0.8)
    fits = [
        _fit_excess(a[band == i], b[band == i], np.ones((band == i).sum()), Z80**2, share=0.8)
        if (band == i).sum() >= _MIN_PAIRS
        else pooled
        for i in range(len(_SPREAD_EDGES) + 1)
    ]
    return lambda size: fits[int(np.searchsorted(_SPREAD_EDGES, size, side="right"))]


def _day_dispersion(wide: pd.DataFrame, n: int) -> float:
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
    scaled_ss_median = _chi2_median(k) / k
    phi = _fit_excess(ss, k * m, k * m**2, scaled_ss_median)
    return 0.0 if math.isnan(phi) else phi


def _shrunk(delta: np.ndarray, var: np.ndarray) -> np.ndarray:
    d2 = np.maximum(delta**2, 1e-12)
    return delta * np.clip(1 - var / d2, 0.0, 1.0)


def _z(prev: float, cur: float, rel: float) -> tuple[float, float]:
    m = (prev + cur) / 2
    sd = math.sqrt(2 / (m + 0.5) + rel)
    return math.log((cur + 0.5) / (prev + 0.5)) / sd, sd


def _call(z: float) -> Call:
    return "shift" if abs(z) > Z_FLAG else "steady"


def _date(text: object) -> date:
    return date.fromisoformat(str(text))


def _in_season(date_from: date, date_to: date) -> bool:
    for year in (date_from.year - 1, date_from.year):
        opens = date(year, *SEASON_FROM)
        closes = date(year + 1, *SEASON_TO)
        if date_from <= closes and date_to >= opens:
            return True
    return False


@dataclass(frozen=True)
class LastYear:
    before: float
    after: float

    @property
    def log_move(self) -> float:
        return math.log((self.after + 0.5) / (self.before + 0.5))

    @property
    def variance(self) -> float:
        return 1 / (self.before + 0.5) + 1 / (self.after + 0.5)


def _last_year(snap: Snapshot, cur_from: date, cur_to: date, n: int) -> dict[tuple, LastYear]:
    import pandas as pd

    turn = cur_to - YEAR_IN_WEEKS
    days = snap.totals(
        "campaign", date_from=cur_from - YEAR_IN_WEEKS, date_to=turn + timedelta(days=n)
    )
    if days.empty:
        return {}
    days["conversions"] = days["conversions"].fillna(0.0)
    days["after"] = days["date"] > pd.Timestamp(turn)
    out = {}
    for key, g in days.groupby(_KEY):
        if g["date"].nunique() < 2 * n:
            continue
        before = float(g.loc[~g["after"], "conversions"].sum())
        after = float(g.loc[g["after"], "conversions"].sum())
        if before + after >= MIN_LAST_YEAR_COUNT:
            out[key] = LastYear(before, after)
    return out


@dataclass(frozen=True)
class ChangeDetection:
    window_days: int = 7
    lag_days: int = 0
    noise: Literal["week", "day"] = "day"
    delay: DelayForecast = field(default_factory=DelayForecast)
    history_days: int = 91

    title = "What changed against the window before, and whether it is real"

    @property
    def key(self) -> AnalysisKey:
        lag = f",lag={self.lag_days}" if self.lag_days else ""
        return AnalysisKey(
            "change",
            6,
            f"window={self.window_days}{lag},noise={self.noise},horizon={self.delay.horizon_days}",
        )

    @property
    def requires(self) -> tuple[Requirement, ...]:
        return (has("conversions"), spans(2 * self.window_days + self.lag_days))

    def scopes(self, prof: DataProfile) -> list[Scope]:
        return [Scope(TOTAL, "campaign")]

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]:
        import pandas as pd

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
        drift, pairs = _week_drift(wide, n)
        model = self.noise if self.noise == "day" or not math.isnan(drift) else "day"
        rel = drift if model == "week" else 2 * phi / n
        spread = _next_spread(_known_by_day(days), n)
        ahead = spread if spread is not None else (lambda size: rel)

        now = days[days["date"] >= pd.Timestamp(prev_from)].copy()
        now["cur"] = now["date"] >= pd.Timestamp(cur_from)
        now["offset"] = (now["date"] - pd.Timestamp(prev_from)).dt.days % n
        segments = self._segments(snap, now, prev_from, cur_to)
        seasonal = _in_season(cur_to + timedelta(days=1), cur_to + timedelta(days=n))
        last_year = _last_year(snap, cur_from, cur_to, n) if seasonal else {}
        rows = {
            c: now[c].to_numpy()
            for c in (
                "value",
                "s",
                "seen",
                "unknown",
                "clicks",
                "cur",
                "offset",
                "date",
                "age",
                "entity_name",
                "upload_ids",
            )
        }
        keyed = now.groupby(_KEY)
        codes = keyed.ngroup().to_numpy()
        group_keys = list(keyed.size().index)
        order = np.argsort(codes, kind="stable")
        order = order[codes[order] >= 0]
        cuts = np.flatnonzero(np.diff(codes[order])) + 1
        by_offset = _by_offset(now)
        findings = []
        for key, idx in zip(group_keys, np.split(order, cuts), strict=True):
            g = {c: a[idx] for c, a in rows.items()}
            if not (_total(g["value"]) > 0 or g["unknown"].any()):
                continue
            findings += self._findings(
                key,
                g,
                by_offset.get(key),
                segments.get(key, {}),
                rho,
                phi,
                rel,
                ahead,
                model,
                pairs,
                (prev_from, cur_from, cur_to),
                seasonal,
                last_year.get(key),
            )
        return findings

    def _segments(
        self, snap: Snapshot, now: pd.DataFrame, date_from: date, date_to: date
    ) -> dict[tuple, dict[Breakdown, _Segments]]:
        out: dict[tuple, dict[Breakdown, _Segments]] = {}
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
            seg = (
                cells.groupby([*_KEY, "segment", "cur"])["value"]
                .sum()
                .unstack("cur")
                .reindex(columns=[False, True])
                .fillna(0.0)
            )
            s_var = (
                cells[cells["cur"]]
                .groupby([*_KEY, "segment"])["s"]
                .sum()
                .reindex(seg.index)
                .fillna(0.0)
                .to_numpy()
            )
            names = seg.index.get_level_values("segment").to_numpy()
            previous, current = seg[False].to_numpy(), seg[True].to_numpy()
            for key, sl in _spans(seg.index.droplevel("segment")).items():
                out.setdefault(key, {})[bd] = _Segments(
                    names[sl], previous[sl], current[sl], s_var[sl]
                )
        return out

    def _findings(
        self,
        key: tuple,
        g: dict[str, np.ndarray],
        by_offset: _ByOffset | None,
        segments: dict[Breakdown, _Segments],
        rho: float,
        phi: float,
        rel: float,
        ahead: Callable[[float], float],
        model: str,
        pairs: int,
        dates: tuple[date, date, date],
        seasonal: bool,
        last_year: LastYear | None,
    ) -> list[Finding]:
        import pandas as pd

        n, h = self.window_days, self.delay.horizon_days
        prev_from, cur_from, cur_to = dates
        windows = {}
        for is_cur, m in ((False, ~g["cur"]), (True, g["cur"])):
            s = g["s"][m]
            var = (1 - rho) * float((s**2).sum()) + rho * float(s.sum()) ** 2
            total, seen = _total(g["value"][m]), _total(g["seen"][m])
            lo, hi = _log_interval(total, seen, var) if var > 0 else (total, total)
            windows[is_cur] = (
                total,
                lo,
                hi,
                seen,
                var,
                bool(g["unknown"][m].any()),
                _total(g["clicks"][m]),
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
        young = g["date"][g["s"] > 0]
        check_on = (
            (pd.Timestamp(young.max()) + pd.Timedelta(days=h)).date() if len(young) else cur_to
        )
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
        if by_offset is not None and g["cur"].any() and not g["cur"].all():
            p_d, c_d = by_offset.value_prev, by_offset.value_cur
            v = p_d + c_d + phi * (p_d**2 + c_d**2) + by_offset.s_cur**2
            part = _shrunk(c_d - p_d, v) * sign
            i = int(np.argmax(part))
            holds_a_third_of_change = part[i] >= abs(cur - prev) / 3
            if part[i] > 0 and holds_a_third_of_change:
                steps.append(
                    Step(
                        "change.day",
                        {
                            "day": (
                                cur_from + timedelta(days=int(by_offset.offsets[i]))
                            ).isoformat(),
                            "prev": float(p_d[i]),
                            "cur": float(c_d[i]),
                            "part": float(part[i] * sign),
                            "of": cur - prev,
                        },
                    )
                )
        for bd, rows in segments.items():
            m = (rows.previous + rows.current) / 2
            v = rows.previous + rows.current + rel * m**2 + rows.s_var**2
            part = _shrunk(rows.current - rows.previous, v) * sign
            i = int(np.argmax(part))
            if part[i] > 0:
                steps.append(
                    Step(
                        "change.segment",
                        {
                            "segment": Segment.parse(bd, str(rows.names[i])).label(),
                            "key": str(rows.names[i]),
                            "breakdown": bd.key,
                            "prev": float(rows.previous[i]),
                            "cur": float(rows.current[i]),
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
            str(max(named)) if len(named := g["entity_name"][pd.notna(g["entity_name"])]) else "",
        )
        subject = Subject(entity, Segment(TOTAL))
        flags = frozenset({Flag.IMMATURE}) if (g["cur"] & (g["age"] < h)).any() else frozenset()
        evidence = Evidence(
            len(g["value"]), cur, prev_from, cur_to, _upload_ids(g["upload_ids"]), tuple(steps)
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
        next_window_partly_known = self.lag_days > 0
        has_no_level = c_unknown
        if next_window_partly_known or has_no_level:
            return out
        both_windows_poisson = 2 / (cur + 0.5)
        delay_spread = c_var / (cur + 0.5) ** 2
        point, season_spread = cur, 0.0
        next_values: dict[str, float | int | str] = {"days": n, "call": call}
        if seasonal and last_year is not None:
            point = max(0.0, (cur + 0.5) * math.exp(last_year.log_move) - 0.5)
            season_spread = last_year.variance
            next_values |= {"last_year_before": last_year.before, "last_year": last_year.after}
        elif seasonal:
            flags = flags | {Flag.NO_SEASON_PRECEDENT}
        f_sd = math.sqrt(both_windows_poisson + ahead(cur) + delay_spread + season_spread)
        centre = math.log(point + 0.5)
        lo = max(0.0, math.exp(centre - Z80 * f_sd) - 0.5)
        hi = math.exp(centre + Z80 * f_sd) - 0.5
        nxt = Step("change.next", {"point": point, **next_values})
        out.append(
            Finding(
                subject=subject,
                metric=Metric.CONVERSIONS,
                value=Interval(point, lo, hi, 0.8),
                evidence=Evidence(
                    len(g["value"]), cur, prev_from, cur_to, evidence.upload_ids, (*steps, nxt)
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
