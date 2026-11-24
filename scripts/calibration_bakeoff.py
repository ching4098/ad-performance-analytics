"""Compare calibration designs on a replayed ledger, offline.

An analysis never reads scores, so the raw forecasts in a replay's ledger do not depend on
calibration. Replaying day by day, fitting a design on the scores known before each day
(made before it, resolved by it) and applying it to that day's raw forecasts, gives exactly
what the engine would have logged with that design. Design `current` reproduces the
ledger's own corrected intervals; the script checks that before reporting anything.

Usage: python scripts/calibration_bakeoff.py WAREHOUSE.duckdb [--out results.json]

Pass rule, fixed before the runs (docs/findings/2026-11-calibration.md): corrected 80%
coverage within 75% to 85% for each family (delay day forecasts, campaign-total conversions,
campaign-total cost per conversion, segment click rate) and for every size band of a family
with at least 200 scored forecasts. Judged on forecasts made once the current engine could
act on their stratum (20 scores before the day), the same rows for every design. Size is
the forecast's expected events (conversions, or clicks for click rate), banded
<1, 1-5, 5-25, 25-100, 100-1000, 1000+.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf import engine

BANDS = (0.0, 1.0, 5.0, 25.0, 100.0, 1000.0, math.inf)
BAND_NAMES = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")
MIN_SCORED, SHRINK = 20, 30.0


def band(size: np.ndarray) -> np.ndarray:
    return np.array(BAND_NAMES, dtype=object)[np.searchsorted(BANDS, size, side="right") - 1]


def family(analysis: str, metric: str) -> str:
    name = analysis.split("@")[0]
    if name == "campaign_total":
        return f"total_{metric.lower()}"
    if name == "segment_ranking":
        return f"segment_{metric.lower()}"
    return name


def _size(metric: str, raw_point: float, evidence: str) -> float:
    steps = {s["code"]: s["values"] for s in json.loads(evidence)["steps"]}
    if "ranking.forecast" in steps:
        trials = steps["ranking.forecast"]["trials"]
        # cost per conversion is ranked as conversions per unit of spend
        return (
            trials * raw_point
            if metric != "CPA"
            else steps["ranking.forecast"]["exposure"] / raw_point
        )
    if metric == "CPA":
        return steps["total.days"]["point"]
    return raw_point


def load(path: Path) -> pd.DataFrame:
    con = duckdb.connect(str(path), read_only=False)  # scoring writes its memo
    # every outcome known on the last day, into engine.score_memo
    scored = sum(r.n for r in engine.track_record(con))
    first = con.execute("SELECT min(date) FROM engine.observations").fetchone()[0]
    # An outcome resolved on day R reads only uploads known by R, so later uploads leave
    # one memo row per estimate and cut; the replays read each estimate from one cut.
    scores = con.execute(
        "SELECT estimate_id, any_value(resolved_on) AS resolved_on, any_value(actual) AS actual "
        "FROM engine.score_memo WHERE actual IS NOT NULL GROUP BY 1"
    ).df()
    est = con.execute(
        "SELECT estimate_id, analysis, stratum, metric, as_of, raw_point, raw_lo, raw_hi, "
        "point, lo, hi, interval_level, evidence, baselines['naive'] AS naive "
        "FROM engine.estimates WHERE stratum IS NOT NULL"
    ).df()
    con.close()
    df = est.merge(scores, on="estimate_id", how="inner")
    if len(df) != scored:
        raise SystemExit(f"read {len(df)} scores, the engine's track record has {scored}")
    df["size"] = [
        _size(m, p, e) for m, p, e in zip(df.metric, df.raw_point, df.evidence, strict=True)
    ]
    df = df.drop(columns="evidence")
    df["family"] = [family(a, m) for a, m in zip(df.analysis, df.metric, strict=True)]
    df["band"] = band(df["size"].to_numpy())
    df["as_of"] = pd.to_datetime(df["as_of"])
    df["resolved_on"] = pd.to_datetime(df["resolved_on"])
    # CampaignTotal learns the days' correlation forward once 2h dates have matured (h = 7,
    # each date matures h days after it), in-sample before: a change of method on a known day.
    forward = df.as_of >= pd.Timestamp(first) + pd.Timedelta(days=3 * 7 - 1)
    total = df.analysis.str.startswith("campaign_total")
    df["stratum_r"] = np.where(
        total, df.stratum + np.where(forward, ",forward", ",in_sample"), df.stratum
    )
    return df.reset_index(drop=True)


# ------------------------------------------------------------------------ scales


class Scale:
    """A monotone increasing transform h(x) per forecast, with its inverse."""

    def __init__(self, kind: str, df: pd.DataFrame):
        #: "eventsnb" is the events scale with no bias for rates: only the range moves
        self.rate_bias = kind != "eventsnb"
        self.kind = "events" if kind == "eventsnb" else kind
        self.metric = df["metric"].to_numpy()
        p = np.maximum(df["raw_point"].to_numpy(dtype=float), 1e-12)
        self.k = np.where(self.metric == "CONVERSIONS", 1.0, df["size"].to_numpy() / p)
        self.ep = df["size"].to_numpy() * p  # for cost per conversion: events = E p / x
        self.rate = np.isin(self.metric, ["CTR", "CVR"])
        self.cpa = self.metric == "CPA"

    def h(self, x: np.ndarray) -> np.ndarray:
        x = np.maximum(np.asarray(x, dtype=float), 0.0)
        if self.kind == "log05":
            return np.log(x + 0.5)
        if self.kind == "events":
            out = np.log(x * self.k + 0.5)
            with np.errstate(divide="ignore"):
                cpa = -np.log(self.ep / np.maximum(x, 1e-300) + 0.5)
            return np.where(self.cpa, cpa, out)
        if self.kind == "logit":
            c = 0.5 / np.where(self.rate, self.k, 1.0)
            logit = np.log((x + c) / np.maximum(1 - x + c, 1e-12))
            return np.where(
                self.rate, logit, np.where(self.cpa, np.log(np.maximum(x, 1e-300)), np.log(x + 0.5))
            )
        raise ValueError(self.kind)

    def inv(self, y: np.ndarray) -> np.ndarray:
        if self.kind == "log05":
            return np.exp(y) - 0.5
        if self.kind == "events":
            plain = (np.exp(y) - 0.5) / self.k
            with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
                cpa = self.ep / np.maximum(np.exp(-y) - 0.5, 1e-12)
            return np.where(self.cpa, cpa, plain)
        if self.kind == "logit":
            c = 0.5 / np.where(self.rate, self.k, 1.0)
            e = np.exp(y)
            logit = (e * (1 + c) - c) / (1 + e)
            return np.where(self.rate, logit, np.where(self.cpa, np.exp(y), np.exp(y) - 0.5))
        raise ValueError(self.kind)


def _z(sc: Scale, actual, centre, lo, hi, point) -> np.ndarray:
    hp = sc.h(point)
    down = np.maximum(hp - sc.h(lo), 1e-6)
    up = np.maximum(sc.h(hi) - hp, 1e-6)
    gap = sc.h(actual) - centre
    return np.where(gap >= 0, gap / up, -gap / down)


# ------------------------------------------------------------------------ designs


def _wquantile(x: np.ndarray, wt: np.ndarray, q: float) -> float:
    if np.all(wt == wt[0]):
        return float(np.quantile(x, q))
    order = np.argsort(x)
    cum = np.cumsum(wt[order])
    return float(x[order][np.searchsorted(cum, q * cum[-1])])


def _fit_group(
    sc: Scale,
    g: np.ndarray,
    d: pd.DataFrame,
    level: float,
    wt: np.ndarray,
    prior: tuple[float, float] = (1.0, 1.0),
) -> tuple[float, float, int]:
    """(bias, widen) for rows g, shrunk toward `prior` by n / (n + SHRINK), with n the
    effective number of scores under the weights `wt` (all 1 without recency)."""
    n = len(g)
    if n < MIN_SCORED:
        return prior[0], prior[1], n
    wg = wt[g]
    n_eff = float(wg.sum() ** 2 / (wg**2).sum())
    w = n_eff / (n_eff + SHRINK)
    ha = sc.h(d.actual.to_numpy())[g]
    hp = sc.h(d.raw_point.to_numpy())[g]
    mean_r = float(np.average(ha - hp, weights=wg))
    if not sc.rate_bias and sc.rate[g].all():
        mean_r, prior = 0.0, (1.0, prior[1])
    bias = math.exp(mean_r * w + math.log(prior[0]) * (1 - w))
    z = _z(
        sc,
        d.actual.to_numpy(),
        sc.h(bias * d.raw_point.to_numpy()),
        d.raw_lo.to_numpy(),
        d.raw_hi.to_numpy(),
        d.raw_point.to_numpy(),
    )[g]
    widen = prior[1] + (_wquantile(z, wg, level) - prior[1]) * w
    return bias, max(widen, 0.05), n


def _quantile_slope(
    logz: np.ndarray, x: np.ndarray, level: float, wt: np.ndarray
) -> tuple[float, float]:
    """Linear quantile regression of logz on x at `level`, by a grid over the slope."""
    best = (math.inf, 0.0, 0.0)
    for beta in np.linspace(-1.0, 1.0, 81):
        resid = logz - beta * x
        a = _wquantile(resid, wt, level)
        u = resid - a
        loss = float((wt * np.where(u >= 0, level * u, (level - 1) * u)).sum())
        if loss < best[0]:
            best = (loss, a, float(beta))
    return best[1], best[2]


def design(name: str, train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    """Corrected (point, lo, hi) for `test`, fitted on `train`. Never reads test outcomes.

    `name` is scale/strata/half-life: scale log05 (the engine's), events or logit; strata
    stratum (the engine's), bands (size bands shrunk toward the stratum's fit), bands_id
    (size bands shrunk toward no change) or smooth (widening log-linear in log size); and
    the half-life in days of the weight on older scores, or `all` for equal weights.
    """
    scale, strata, half, *regime = name.split("/")
    if regime:  # campaign totals: a stratum per way of learning the days' correlation
        train = train.assign(stratum=train.stratum_r)
        test = test.assign(stratum=test.stratum_r)
    both = pd.concat([train, test], ignore_index=True)
    sc = Scale(scale, both)
    nt = len(train)
    level = float(both.interval_level.iloc[0])
    wt = np.ones(len(both))
    if half != "all" and nt:
        age = (test.as_of.iloc[0] - both.as_of).dt.days.to_numpy(dtype=float)
        wt = 0.5 ** (age / float(half))
    bias = np.ones(len(test))
    widen = np.ones(len(test))
    widen_up = np.full(len(test), np.nan)  # NaN: the same as `widen`
    train_groups = defaultdict(list)
    for i, key in enumerate(zip(train.analysis, train.stratum, strict=True)):
        train_groups[key].append(i)
    test_groups = defaultdict(list)
    for i, key in enumerate(zip(test.analysis, test.stratum, strict=True)):
        test_groups[key].append(i)
    if strata == "pooled":
        return _pooled(sc, both, nt, test, level, wt, train_groups, test_groups, scale)
    for key, ti in test_groups.items():
        gi = np.array(train_groups.get(key, []), dtype=int)  # rows of `both` too
        ti = np.array(ti)
        b0, w0, n = _fit_group(sc, gi, both, level, wt)
        if strata == "stratum":
            bias[ti], widen[ti] = b0, w0
        elif strata in ("bands", "bands_id"):
            prior = (1.0, 1.0) if strata == "bands_id" else (b0, w0)
            tb = test.band.to_numpy()[ti]
            trb = both.band.to_numpy()[gi] if len(gi) else np.array([], dtype=object)
            for bname in set(tb):
                sel = ti[tb == bname]
                gb = gi[trb == bname] if len(gi) else gi
                b, w, _ = _fit_group(sc, gb, both, level, wt, prior)
                bias[sel], widen[sel] = b, w
        elif strata == "quad":
            bias[ti], widen[ti] = b0, w0
            if n < MIN_SCORED or w0 <= 1.0:
                continue  # over-covering strata narrow by the multiplier, as now
            # under-covering: add one log-variance to every side, sized so that the
            # weighted 80% of scored distances fall inside, shrunk by n / (n + SHRINK)
            wg = wt[gi]
            n_eff = float(wg.sum() ** 2 / (wg**2).sum())
            shrink = n_eff / (n_eff + SHRINK)
            p = both.raw_point.to_numpy()
            hc = sc.h(b0 * p)
            hp = sc.h(p)
            down = np.maximum(hp - sc.h(both.raw_lo.to_numpy()), 1e-6)
            up = np.maximum(sc.h(both.raw_hi.to_numpy()) - hp, 1e-6)
            gap = sc.h(both.actual.to_numpy()) - hc
            side = np.where(gap >= 0, up, down)[gi]
            g = np.abs(gap[gi])
            lo_e, hi_e = 0.0, float(np.max(g) ** 2) + 1.0
            for _ in range(50):
                e = (lo_e + hi_e) / 2
                if _wquantile(g / np.sqrt(side**2 + e), wg, level) > 1.0:
                    lo_e = e
                else:
                    hi_e = e
            e = hi_e * shrink
            widen[ti] = np.sqrt(1.0 + e / down[nt + ti] ** 2)
            widen_up[ti] = np.sqrt(1.0 + e / up[nt + ti] ** 2)
        elif strata == "smooth":
            bias[ti] = b0
            if n < MIN_SCORED:
                continue
            wg = wt[gi]
            n_eff = float(wg.sum() ** 2 / (wg**2).sum())
            shrink = n_eff / (n_eff + SHRINK)
            z = _z(
                sc,
                both.actual.to_numpy(),
                sc.h(b0 * both.raw_point.to_numpy()),
                both.raw_lo.to_numpy(),
                both.raw_hi.to_numpy(),
                both.raw_point.to_numpy(),
            )[gi]
            logz = np.log(np.maximum(z, 1e-3))
            x_all = np.log1p(both["size"].to_numpy())
            centre_x = float(np.median(x_all[gi]))
            _, beta = _quantile_slope(logz, x_all[gi] - centre_x, level, wg)
            beta *= shrink
            a = _wquantile(logz - beta * (x_all[gi] - centre_x), wg, level)
            fitted = np.exp(a + beta * (x_all[nt + ti] - centre_x))
            widen[ti] = np.maximum(1.0 + (fitted - 1.0) * shrink, 0.05)
        else:
            raise ValueError(name)
    return _apply(
        test, bias, widen, Scale(scale, test), np.where(np.isnan(widen_up), widen, widen_up)
    )


def _pooled(sc, both, nt, test, level, wt, train_groups, test_groups, scale) -> pd.DataFrame:
    """Stratum fit as the engine does, times a size-band factor learned across all strata of
    the analysis: the band's own 80% quantile of distance relative to the stratum-corrected
    interval, shrunk to 1 by n / (n + SHRINK)."""
    nb = len(both)
    b_all, w_all = np.ones(nb), np.ones(nb)
    for key in set(train_groups) | set(test_groups):
        gi = np.array(train_groups.get(key, []), dtype=int)
        b0, w0, _ = _fit_group(sc, gi, both, level, wt)
        rows = np.concatenate([gi, nt + np.array(test_groups.get(key, []), dtype=int)])
        b_all[rows], w_all[rows] = b0, w0
    actual, p = both.actual.to_numpy(), both.raw_point.to_numpy()
    z = _z(sc, actual, sc.h(b_all * p), both.raw_lo.to_numpy(), both.raw_hi.to_numpy(), p)
    ratio = z / w_all
    is_train = np.arange(nb) < nt
    analysis, bands = both.analysis.to_numpy(), both.band.to_numpy()
    acted = (b_all != 1.0) | (w_all != 1.0)  # the stratum had enough scores
    fw = np.ones(nb)
    for a in set(test.analysis):
        for b in set(bands[nt:][analysis[nt:] == a]):
            g = np.flatnonzero(is_train & acted & (analysis == a) & (bands == b))
            t = np.flatnonzero(~is_train & (analysis == a) & (bands == b))
            if len(g) < MIN_SCORED:
                continue
            wg = wt[g]
            n_eff = float(wg.sum() ** 2 / (wg**2).sum())
            s = n_eff / (n_eff + SHRINK)
            fw[t] = 1.0 + (_wquantile(ratio[g], wg, level) - 1.0) * s
    bias = b_all[nt:]
    widen = np.where(acted[nt:], np.maximum(w_all[nt:] * fw[nt:], 0.05), 1.0)
    return _apply(test, bias, widen, Scale(scale, test))


def _apply(test: pd.DataFrame, bias, widen, sc: Scale, widen_up=None) -> pd.DataFrame:
    """Same rule as `_calibration.correct`, on the design's scale."""
    widen_up = widen if widen_up is None else widen_up
    p, lo, hi = (test[c].to_numpy(dtype=float) for c in ("raw_point", "raw_lo", "raw_hi"))
    hp = sc.h(p)
    down = np.maximum(hp - sc.h(lo), 1e-6)
    up = np.maximum(sc.h(hi) - hp, 1e-6)
    centre = sc.h(p * bias)
    count = test.metric.to_numpy() == "CONVERSIONS"
    floor = np.where(count, test.naive.to_numpy(dtype=float), 0.0)
    point = np.maximum(p * bias, floor)
    new_lo = sc.inv(centre - down * widen)
    new_hi = sc.inv(centre + up * widen_up)
    ident = (bias == 1.0) & (widen == 1.0) & (widen_up == 1.0)
    out_lo = np.where(ident, lo, np.minimum(np.maximum(new_lo, floor), point))
    out_hi = np.where(ident, hi, np.maximum(np.nan_to_num(new_hi, nan=np.inf), point))
    return pd.DataFrame(
        {
            "c_point": np.where(ident, p, point),
            "c_lo": out_lo,
            "c_hi": out_hi,
            "bias": bias,
            "widen": widen,
        }
    )


def replay(df: pd.DataFrame, name: str) -> pd.DataFrame:
    parts = []
    for day in sorted(df.as_of.unique()):
        train = df[(df.as_of < day) & (df.resolved_on <= day)].reset_index(drop=True)
        test = df[df.as_of == day].reset_index(drop=True)
        out = design(name, train, test)
        parts.append(pd.concat([test[["estimate_id"]], out], axis=1))
    return df.merge(pd.concat(parts), on="estimate_id")


def gate_rows(df: pd.DataFrame) -> np.ndarray:
    """Rows whose (analysis, stratum) had MIN_SCORED scores before the day: the current
    engine could act on them. The same rows for every design."""
    ok = np.zeros(len(df), dtype=bool)
    # strata as they were before totals were split by how ρ was learned
    base = df.stratum.str.replace(",short_history", "", regex=False)
    for _, g in df.assign(stratum=base).groupby(["analysis", "stratum"]):
        for day, rows in g.groupby("as_of"):
            known = int(((g.as_of < day) & (g.resolved_on <= day)).sum())
            ok[rows.index] = known >= MIN_SCORED
    return ok


def summarise(r: pd.DataFrame) -> dict:
    cov = (r.c_lo <= r.actual) & (r.actual <= r.c_hi)
    cov_raw = (r.raw_lo <= r.actual) & (r.actual <= r.raw_hi)
    ape = (r.c_point - r.actual).abs() / np.maximum(r.actual, 1.0)
    ape_raw = (r.raw_point - r.actual).abs() / np.maximum(r.actual, 1.0)
    width = np.log((r.c_hi + 1e-9) / (r.c_lo + 1e-9).clip(lower=1e-9))
    return {
        "n": len(r),
        "coverage_raw": float(cov_raw.mean()),
        "coverage": float(cov.mean()),
        "median_ape_raw": float(ape_raw.median()),
        "median_ape": float(ape.median()),
        "weighted_ape": float((r.c_point - r.actual).abs().sum() / max(r.actual.sum(), 1.0)),
        "weighted_ape_raw": float((r.raw_point - r.actual).abs().sum() / max(r.actual.sum(), 1.0)),
        "median_log_width": float(np.median(width[np.isfinite(width)]))
        if np.isfinite(width).any()
        else None,
    }


DESIGNS = (
    "log05/stratum/all",
    "events/stratum/all",
    "logit/stratum/all",
    "events/bands/all",
    "events/pooled/all",
    "events/smooth/all",
    "events/quad/all",
    "log05/stratum/all/r",
    "events/bands/all/r",
    "events/pooled/all/r",
    "events/quad/all/r",
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("warehouse", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--designs", default=",".join(DESIGNS))
    args = ap.parse_args()
    df = load(args.warehouse)
    df["gate"] = gate_rows(df)
    result: dict = {"rows": len(df), "gate_rows": int(df.gate.sum()), "designs": {}}
    for name in args.designs.split(","):
        # "logged": the corrected intervals the engine itself logged in this ledger
        r = (
            df.assign(c_point=df.point, c_lo=df.lo, c_hi=df.hi)
            if name == "logged"
            else replay(df, name)
        )
        if name == "log05/stratum/all":
            # On a ledger logged before size calibration this must be 0: the harness
            # reproduces what that engine logged.
            off = (np.abs(r.c_lo - r.lo) > 1e-6 * (1 + np.abs(r.lo))) | (
                np.abs(r.c_hi - r.hi) > 1e-6 * (1 + np.abs(r.hi))
            )
            result["current_mismatch"] = int(off.sum())
        out = {}
        for scope, rows in (("gate", r[r.gate]), ("all", r)):
            for fam, g in rows.groupby("family"):
                out[f"{scope}|{fam}|all"] = summarise(g)
                for b, gb in g.groupby("band"):
                    out[f"{scope}|{fam}|{b}"] = summarise(gb)
        result["designs"][name] = out
        print(
            name,
            json.dumps(
                {
                    k: (v["n"], round(v["coverage"], 3))
                    for k, v in out.items()
                    if k.startswith("gate")
                }
            ),
        )
    if args.out:
        args.out.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
