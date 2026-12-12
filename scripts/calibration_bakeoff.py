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
        return (
            trials * raw_point
            if metric != "CPA"
            else steps["ranking.forecast"]["exposure"] / raw_point
        )
    if metric == "CPA":
        return steps["total.days"]["point"]
    return raw_point


def load(path: Path) -> pd.DataFrame:
    con = duckdb.connect(str(path), read_only=False)
    scored = sum(r.n for r in engine.track_record(con))
    first = con.execute("SELECT min(date) FROM engine.observations(DATE 'infinity')").fetchone()[0]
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
    horizon_days = 7
    first_forward_day = 2 * horizon_days + horizon_days - 1
    forward = df.as_of >= pd.Timestamp(first) + pd.Timedelta(days=first_forward_day)
    total = df.analysis.str.startswith("campaign_total")
    df["stratum_r"] = np.where(
        total, df.stratum + np.where(forward, ",forward", ",in_sample"), df.stratum
    )
    return df.reset_index(drop=True)


class Scale:
    def __init__(self, kind: str, df: pd.DataFrame):
        self.rate_bias = kind != "eventsnb"
        self.kind = "events" if kind == "eventsnb" else kind
        self.metric = df["metric"].to_numpy()
        p = np.maximum(df["raw_point"].to_numpy(dtype=float), 1e-12)
        self.k = np.where(self.metric == "CONVERSIONS", 1.0, df["size"].to_numpy() / p)
        self.ep = df["size"].to_numpy() * p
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
    scale, strata, half, *regime = name.split("/")
    if regime:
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
    widen_up = np.full(len(test), np.nan)
    train_groups = defaultdict(list)
    for i, key in enumerate(zip(train.analysis, train.stratum, strict=True)):
        train_groups[key].append(i)
    test_groups = defaultdict(list)
    for i, key in enumerate(zip(test.analysis, test.stratum, strict=True)):
        test_groups[key].append(i)
    if strata == "pooled":
        return _pooled(sc, both, nt, test, level, wt, train_groups, test_groups, scale)
    for key, ti in test_groups.items():
        gi = np.array(train_groups.get(key, []), dtype=int)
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
                continue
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
    acted = (b_all != 1.0) | (w_all != 1.0)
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


def strata_before_totals_split(stratum: pd.Series) -> pd.Series:
    return stratum.str.replace(",short_history", "", regex=False)


def gate_rows(df: pd.DataFrame) -> np.ndarray:
    ok = np.zeros(len(df), dtype=bool)
    base = strata_before_totals_split(df.stratum)
    for _, g in df.assign(stratum=base).groupby(["analysis", "stratum"]):
        for day, rows in g.groupby("as_of"):
            known = int(((g.as_of < day) & (g.resolved_on <= day)).sum())
            ok[rows.index] = known >= MIN_SCORED
    return ok


def _within(x: pd.Series, lo: pd.Series, hi: pd.Series) -> pd.Series:
    return (
        ((lo <= x) & (x <= hi))
        | np.isclose(x, lo, rtol=1e-9, atol=0.0)
        | np.isclose(x, hi, rtol=1e-9, atol=0.0)
    )


def summarise(r: pd.DataFrame) -> dict:
    cov = _within(r.actual, r.c_lo, r.c_hi)
    cov_raw = _within(r.actual, r.raw_lo, r.raw_hi)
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
    ap = argparse.ArgumentParser(
        description="Compare calibration designs on a replayed ledger, offline. Pass a copy of"
        " the replay warehouse: scoring writes engine.score_memo."
    )
    ap.add_argument("warehouse", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--designs", default=",".join(DESIGNS))
    args = ap.parse_args()
    df = load(args.warehouse)
    df["gate"] = gate_rows(df)
    result: dict = {"rows": len(df), "gate_rows": int(df.gate.sum()), "designs": {}}
    for name in args.designs.split(","):
        r = (
            df.assign(c_point=df.point, c_lo=df.lo, c_hi=df.hi)
            if name == "logged"
            else replay(df, name)
        )
        if name == "log05/stratum/all":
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
