"""Does judging ads on cost change which campaign wins a segment, and is a cost ranking stable?

Criteo Attribution only (the one loaded dataset with a price per impression). Rows split into
random halves by user, as in scripts/hte.py; every headline is run on several split seeds.

Pass/fail criteria, fixed before the runs:
  Q1 cost depends on campaign x context: extra R2 of the interaction >= 3x the shuffled control
     and split-half correlation of cell deviations beats the shuffled control by >= 0.1.
  Q2 the cost-based pick matters: it differs from the rate-based pick in >= 25% of segments and
     the rate-based pick loses >= 5% on the cost scale on half B, beyond the spread across seeds.
  Q3 a ranking is stable: mean split-half Spearman within segment >= 0.5. Shrinkage "buys"
     stability if it adds >= 0.05.
  Q4 price already reflects performance: slope of relative conversion rate on relative cost per
     impression across segments within a campaign >= 0.7 (rate rises one for one with price,
     so CPA is flat); not priced in if <= 0.3.

Usage: python scripts/cost.py [--seeds 1 2 3] [--out path.json]
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass

import duckdb
import hte
import numpy as np
import pandas as pd

from adperf.config import get_settings

AXES = ("cat1", "cat2", "cat4", "cat6", "cat8", "cat9", "day_of_week")
MIN_CELL = hte.MIN_CELL_PICK  # impressions per campaign x segment in each half
MIN_ADS = hte.MIN_ADS_PICK
PRIOR_CONV = 10.0  # pseudo-conversions in the shrunk estimate, fixed before the runs
MIN_CLICKS_CELL = 30  # clicks per half for a cost-per-click cell
VALUES = ("n", "cost", "cost2", "lc", "lc2", "click", "conv", "attr")


def load(c: duckdb.DuckDBPyConnection) -> dict[str, np.ndarray]:
    raw = c.execute("""
        select campaign_id::bigint as camp, hash(user_id)::ubigint as h, cost::double as cost,
               click::int as click, conversion::int as conv, attributed::int as attr,
               cat1::bigint as cat1, cat2::bigint as cat2, cat4::bigint as cat4,
               cat6::bigint as cat6, cat8::bigint as cat8, cat9::bigint as cat9,
               ((ts_offset_s // 86400) % 7)::bigint as day_of_week
        from staging.stg_criteo_attribution""").fetchnumpy()
    d = {k: np.asarray(v) for k, v in raw.items()}
    d["camp"] = np.unique(d["camp"], return_inverse=True)[1].astype(np.int32)
    for a in AXES:
        d[a] = np.unique(d[a], return_inverse=True)[1].astype(np.int32)
    return d


def quarter(h: np.ndarray, seed: int) -> np.ndarray:
    """Split users into 4 groups by a salted splitmix64 hash; halves are q<2 and q>=2."""
    with np.errstate(over="ignore"):
        z = h + np.uint64(seed) * np.uint64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    return (z % np.uint64(4)).astype(np.int8)


def shuffle_within(camp: np.ndarray, seg: np.ndarray, seed: int) -> np.ndarray:
    """Permute segment labels within each campaign: keeps its segment mix, kills pairing."""
    rng = np.random.default_rng(seed)
    by_camp = np.argsort(camp, kind="stable")
    by_rand = np.lexsort((rng.random(len(camp)), camp))
    out = np.empty_like(seg)
    out[by_camp] = seg[by_rand]
    return out


def cells(d: dict, seg: np.ndarray, q: np.ndarray) -> pd.DataFrame:
    """Sums per (campaign, segment, quarter)."""
    cost = d["cost"]
    lc = np.log(cost)
    df = pd.DataFrame(
        {
            "ad": d["camp"],
            "seg": seg,
            "q": q,
            "n": 1.0,
            "cost": cost,
            "cost2": cost * cost,
            "lc": lc,
            "lc2": lc * lc,
            "click": d["click"].astype(float),
            "conv": d["conv"].astype(float),
            "attr": d["attr"].astype(float),
        }
    )
    return df.groupby(["ad", "seg", "q"], as_index=False).sum()


def halves(cl: pd.DataFrame) -> pd.DataFrame:
    """One row per (campaign, segment) with _a and _b sums, rows with both halves kept."""
    a = cl[cl["q"] < 2].groupby(["ad", "seg"])[list(VALUES)].sum().add_suffix("_a")
    b = cl[cl["q"] >= 2].groupby(["ad", "seg"])[list(VALUES)].sum().add_suffix("_b")
    return a.join(b, how="inner").reset_index()


def eligible(hb: pd.DataFrame, min_cell: int = MIN_CELL) -> pd.DataFrame:
    e = hb[(hb["n_a"] >= min_cell) & (hb["n_b"] >= min_cell)]
    return e.groupby("seg").filter(lambda g: len(g) >= MIN_ADS).reset_index(drop=True)


# ---- Q1: does cost vary by campaign, segment, and their interaction ----------------------


def ratio_interaction(hb: pd.DataFrame, num: str, den: str, min_den: float) -> dict:
    """Split-half agreement of campaign x segment deviations of log(num/den), weighted by den."""
    e = hb[(hb[f"{den}_a"] >= min_den) & (hb[f"{den}_b"] >= min_den)]
    e = e[(e[f"{num}_a"] > 0) & (e[f"{num}_b"] > 0)]
    if len(e) < 20:
        return {"cells": len(e), "corr": None, "dev_sd": None}
    la = np.log(e[f"{num}_a"] / e[f"{den}_a"])
    lb = np.log(e[f"{num}_b"] / e[f"{den}_b"])
    w = e[f"{den}_a"]
    fit = pd.DataFrame({"ad": e["ad"], "seg": e["seg"], "n": w, "sy": w * la})
    old, hte.RIDGE = hte.RIDGE, 1.0  # the default ridge leaves campaign effects in the residual
    try:
        mu, a, s = hte.fit_additive(fit)
    finally:
        hte.RIDGE = old
    base = mu + a.reindex(e["ad"]).to_numpy() + s.reindex(e["seg"]).to_numpy()
    da, db = la.to_numpy() - base, lb.to_numpy() - base
    wb = e[f"{den}_b"].to_numpy()
    return {
        "cells": len(e),
        "corr": float(np.corrcoef(da, db)[0, 1]),
        "signal_sd": float(np.sqrt(max(np.cov(da, db, aweights=wb)[0, 1], 0.0))),
    }


def q1(d: dict, seed: int) -> dict:
    out: dict = {}
    q = quarter(d["h"], seed)
    for axis in AXES:
        real_cells = cells(d, d[axis], q)
        null_cells = cells(d, shuffle_within(d["camp"], d[axis], seed), q)
        row: dict = {}
        for tag, cl in (("real", real_cells), ("shuffled", null_cells)):
            hb = halves(cl)
            for y, (sy, syy) in {
                "cost_per_imp": ("cost", "cost2"),
                "log_cost": ("lc", "lc2"),
            }.items():
                cc = cl.rename(columns={sy: "sy", syy: "syy"})[["ad", "seg", "q", "n", "sy", "syy"]]
                ev = hte.evaluate(cc)
                row[f"{tag}/{y}"] = {
                    "r2_additive": ev["r2_additive"],
                    "r2_extra": ev["r2_extra_interaction"],
                    "corr": ev["split_half_corr"],
                }
            row[f"{tag}/cpc"] = ratio_interaction(hb, "cost", "click", MIN_CLICKS_CELL)
            row[f"{tag}/cpa"] = ratio_interaction(hb, "cost", "conv", 10)
        out[axis] = row
    return out


def campaign_spread(d: dict) -> dict:
    g = (
        pd.DataFrame(
            {
                "camp": d["camp"],
                "n": 1.0,
                "cost": d["cost"],
                "click": d["click"],
                "conv": d["conv"],
                "attr": d["attr"],
            }
        )
        .groupby("camp")
        .sum()
    )
    g = g[g["n"] >= 5000]
    cpi, cpc, cpa = g["cost"] / g["n"], g["cost"] / g["click"], g["cost"] / g["conv"]
    cpa_attr = g["cost"] / g["attr"]

    def sp(s: pd.Series) -> dict:
        s = s.replace([np.inf, -np.inf], np.nan).dropna()
        return {
            "p10": float(s.quantile(0.1)),
            "p50": float(s.quantile(0.5)),
            "p90": float(s.quantile(0.9)),
            "p90_over_p10": float(s.quantile(0.9) / s.quantile(0.1)),
        }

    return {
        "campaigns": len(g),
        "cost_per_imp": sp(cpi),
        "cost_per_click": sp(cpc),
        "cpa_conv": sp(cpa),
        "cpa_attr": sp(cpa_attr),
        "corr_log_cpi_log_rate": float(
            np.corrcoef(np.log(cpi), np.log((g["conv"] / g["n"]).clip(lower=1e-9)))[0, 1]
        ),
    }


# ---- Q2: does the winner change --------------------------------------------------------


def criteria(e: pd.DataFrame, camp_eff: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """Scores on half A. Higher is better for every one."""
    out = {
        "conv_rate": e["conv_a"] / e["n_a"],
        "conv_per_cost": e["conv_a"] / e["cost_a"],
        "attr_rate": e["attr_a"] / e["n_a"],
        "attr_per_cost": e["attr_a"] / e["cost_a"],
        "click_rate": e["click_a"] / e["n_a"],
        "click_per_cost": e["click_a"] / e["cost_a"],
    }
    for k, col in (("conv", "conv_a"), ("attr", "attr_a")):
        e0 = e["ad"].map(camp_eff[k])
        out[f"{k}_per_cost_shrunk"] = (e[col] + PRIOR_CONV) / (e["cost_a"] + PRIOR_CONV / e0)
    return out


PAIRS = {  # cost-based pick, rate-based pick it is compared with
    "conv_per_cost": "conv_rate",
    "attr_per_cost": "attr_rate",
    "click_per_cost": "click_rate",
    "conv_per_cost_shrunk": "conv_rate",
    "attr_per_cost_shrunk": "attr_rate",
}


def campaign_eff(hb_all: pd.DataFrame) -> dict[str, pd.Series]:
    g = hb_all.groupby("ad")[["conv_a", "attr_a", "cost_a"]].sum()
    return {"conv": g["conv_a"] / g["cost_a"], "attr": g["attr_a"] / g["cost_a"]}


def picks(hb: pd.DataFrame, min_cell: int = MIN_CELL) -> dict:
    e = eligible(hb, min_cell)
    if e.empty:
        return {}
    crit = criteria(e, campaign_eff(hb))
    names = list(crit)
    seg_w = e.groupby("seg")["n_b"].sum()
    cellb = e.assign(
        conv_rate=e["conv_b"] / e["n_b"],
        attr_rate=e["attr_b"] / e["n_b"],
        click_rate=e["click_b"] / e["n_b"],
        cpi=e["cost_b"] / e["n_b"],
    ).set_index(["seg", "ad"])
    pooled_scores = {}
    for k in names:
        num, den = _pool_parts(k)
        g = e.groupby("ad")[[f"{num}_a", f"{den}_a"]].sum()
        pooled_scores[k] = g[f"{num}_a"] / g[f"{den}_a"]
    res: dict = {"segments": int(e["seg"].nunique()), "cells": len(e)}
    pick_ad: dict[str, pd.Series] = {}
    glob_ad: dict[str, pd.Series] = {}
    for k in names:
        e2 = e.assign(s=crit[k])
        pick_ad[k] = e2.loc[e2.groupby("seg")["s"].idxmax()].set_index("seg")["ad"]
        gl = []
        for seg, g in e.groupby("seg"):
            gl.append((seg, pooled_scores[k].reindex(g["ad"]).idxmax()))
        glob_ad[k] = pd.Series(dict(gl))
    w = seg_w.reindex(pick_ad[names[0]].index).to_numpy()

    def policy(ads: pd.Series) -> dict[str, float]:
        """Fill each segment's half-B volume from the chosen campaign, at its half-B rates."""
        t = cellb.reindex(pd.MultiIndex.from_arrays([ads.index, ads.to_numpy()]))
        m = {
            c: float(np.average(t[c], weights=w))
            for c in ("conv_rate", "attr_rate", "click_rate", "cpi")
        }
        return {
            **m,
            "cpa": m["cpi"] / m["conv_rate"],
            "cpa_attr": m["cpi"] / m["attr_rate"],
            "cpc": m["cpi"] / m["click_rate"],
        }

    lift: dict = {}
    absolute: dict = {}
    for k in names:
        per, glo = policy(pick_ad[k]), policy(glob_ad[k])
        lift[k] = {sc: per[sc] / glo[sc] - 1 for sc in per if sc != "cpi"}
        absolute[k] = {"per_segment": per, "global": glo}
    res["lift_vs_global_pick"] = lift
    res["half_b_value"] = absolute
    res["differs"] = {k: float((pick_ad[k] != pick_ad[v]).mean()) for k, v in PAIRS.items()}
    res["differs_from_global"] = {k: float((pick_ad[k] != glob_ad[k]).mean()) for k in names}
    return res


def _pool_parts(k: str) -> tuple[str, str]:
    base = {"conv": "conv", "attr": "attr", "click": "click"}[k.split("_")[0]]
    den = "cost" if "cost" in k else "n"
    return base, den


def q2(d: dict, seed: int, min_cell: int = MIN_CELL) -> dict:
    q = quarter(d["h"], seed)
    out: dict = {}
    for axis in AXES:
        real = picks(halves(cells(d, d[axis], q)), min_cell)
        null = picks(halves(cells(d, shuffle_within(d["camp"], d[axis], seed), q)), min_cell)
        out[axis] = {"real": real, "shuffled": null}
    return out


# ---- Q3: is a cost ranking stable ------------------------------------------------------


def spearman_by_segment(e: pd.DataFrame, a: pd.Series, b: pd.Series, min_ads: int = 5) -> dict:
    df = pd.DataFrame({"seg": e["seg"], "a": a, "b": b}).replace([np.inf, -np.inf], np.nan).dropna()
    cors, ws = [], []
    for _, g in df.groupby("seg"):
        if len(g) >= min_ads and g["a"].nunique() > 1 and g["b"].nunique() > 1:
            cors.append(g["a"].rank().corr(g["b"].rank()))
            ws.append(len(g))
    if not cors:
        return {"segments": 0, "mean_rho": None}
    return {"segments": len(cors), "mean_rho": float(np.average(cors, weights=ws))}


def q3(d: dict, seed: int) -> dict:
    q = quarter(d["h"], seed)
    out: dict = {}
    for axis in AXES:
        hb = halves(cells(d, d[axis], q))
        e = eligible(hb)
        ce = campaign_eff(hb)
        zero_either = (e["conv_a"] == 0) | (e["conv_b"] == 0)
        row: dict = {
            "cells": len(e),
            "share_cells_zero_conv_either_half": float(zero_either.mean()),
            "share_cells_under_10_conv_either_half": float(
                ((e["conv_a"] < 10) | (e["conv_b"] < 10)).mean()
            ),
        }
        rate_a, rate_b = e["conv_a"] / e["n_a"], e["conv_b"] / e["n_b"]
        eff_b = e["conv_b"] / e["cost_b"]
        shr = {}
        for c0 in (2, 5, 10, 20, 50):
            e0 = e["ad"].map(ce["conv"])
            shr[c0] = (e["conv_a"] + c0) / (e["cost_a"] + c0 / e0)
        defined = ~zero_either
        cpa_a = e["cost_a"] / e["conv_a"].where(e["conv_a"] > 0)
        cpa_b = e["cost_b"] / e["conv_b"].where(e["conv_b"] > 0)
        row["rank_rho"] = {
            "conv_rate_A_vs_B": spearman_by_segment(e, rate_a, rate_b),
            "cpa_A_vs_B_defined_cells": spearman_by_segment(
                e[defined], -cpa_a[defined], -cpa_b[defined]
            ),
            "conv_rate_A_vs_B_same_defined_cells": spearman_by_segment(
                e[defined], rate_a[defined], rate_b[defined]
            ),
            "conv_per_cost_A_vs_B": spearman_by_segment(e, e["conv_a"] / e["cost_a"], eff_b),
            **{
                f"shrunk_c0={c0}_A_vs_conv_per_cost_B": spearman_by_segment(e, s, eff_b)
                for c0, s in shr.items()
            },
            "click_rate_A_vs_B": spearman_by_segment(
                e, e["click_a"] / e["n_a"], e["click_b"] / e["n_b"]
            ),
            "click_per_cost_A_vs_B": spearman_by_segment(
                e, e["click_a"] / e["cost_a"], e["click_b"] / e["cost_b"]
            ),
        }
        tot = hb.groupby("ad")[["n_a", "n_b", "conv_a", "conv_b", "cost_a", "cost_b"]].sum()
        rel = {}
        for h in ("a", "b"):
            r0 = e["ad"].map(tot[f"conv_{h}"] / tot[f"n_{h}"])
            f0 = e["ad"].map(tot[f"conv_{h}"] / tot[f"cost_{h}"])
            rel[f"rate_{h}"] = (e[f"conv_{h}"] / e[f"n_{h}"]) / r0
            rel[f"eff_{h}"] = (e[f"conv_{h}"] / e[f"cost_{h}"]) / f0
        row["rank_rho_vs_campaign_level"] = {
            "conv_rate": spearman_by_segment(e, rel["rate_a"], rel["rate_b"]),
            "conv_per_cost": spearman_by_segment(e, rel["eff_a"], rel["eff_b"]),
            "conv_per_cost_shrunk_c0=10": spearman_by_segment(
                e, shr[10] / e["ad"].map(ce["conv"]), rel["eff_b"]
            ),
        }
        agree: dict = {}
        scores = {
            "conv_rate": (rate_a, rate_b),
            "conv_per_cost": (e["conv_a"] / e["cost_a"], eff_b),
            "conv_per_cost_shrunk_c0=10": (shr[10], eff_b),
        }
        for name, (sa, sb) in scores.items():
            t = pd.DataFrame({"seg": e["seg"], "ad": e["ad"], "a": sa, "b": sb})
            top_a = t.loc[t.groupby("seg")["a"].idxmax()].set_index("seg")
            top_b = t.loc[t.groupby("seg")["b"].idxmax()].set_index("seg")
            k = t.groupby("seg").size()
            agree[name] = {
                "share_same_winner": float((top_a["ad"] == top_b["ad"]).mean()),
                "chance": float((1 / k).mean()),
            }
        row["winner_agreement"] = agree
        by_conv = {}
        for k in (0, 5, 10, 20, 50, 100):
            m = (e["conv_a"] >= max(k, 1)) & (e["conv_b"] >= max(k, 1))
            by_conv[k] = {
                "cells": int(m.sum()),
                "cpa": spearman_by_segment(e[m], -cpa_a[m], -cpa_b[m]),
                "rate": spearman_by_segment(e[m], rate_a[m], rate_b[m]),
            }
        row["by_min_conversions"] = by_conv
        out[axis] = row
    return out


# ---- Q4: does the market already price segments in -----------------------------------


@dataclass
class PriceFit:
    slope: float
    lo: float
    hi: float
    signal_rate: float
    signal_eff: float
    cells: int


def price_cells(hb: pd.DataFrame) -> pd.DataFrame:
    e = hb[(hb["n_a"] >= MIN_CELL) & (hb["n_b"] >= MIN_CELL)]
    e = e.groupby("ad").filter(lambda g: len(g) >= 3).copy()
    for h in ("a", "b"):
        tot = e.groupby("ad")[[f"{c}_{h}" for c in ("n", "cost", "conv")]].transform("sum")
        e[f"c_{h}"] = (e[f"cost_{h}"] / e[f"n_{h}"]) / (tot[f"cost_{h}"] / tot[f"n_{h}"])
        e[f"r_{h}"] = (e[f"conv_{h}"] / e[f"n_{h}"]) / (tot[f"conv_{h}"] / tot[f"n_{h}"])
        if h == "b":
            e["w"] = e["n_b"] * tot["conv_b"] / tot["n_b"]
    e = e[e["w"] > 0]
    e["e_a"], e["e_b"] = e["r_a"] / e["c_a"], e["r_b"] / e["c_b"]
    return e


def price_fit(e: pd.DataFrame, boot: int = 200, seed: int = 0) -> PriceFit:
    def slope(t: pd.DataFrame) -> float:
        x, y, w = t["c_a"] - 1, t["r_b"] - 1, t["w"]
        return float((w * x * y).sum() / (w * x * x).sum())

    def sig(t: pd.DataFrame, a: str, b: str) -> float:
        w = t["w"]
        return float((w * (t[a] - 1) * (t[b] - 1)).sum() / w.sum())

    rng = np.random.default_rng(seed)
    groups = {k: g for k, g in e.groupby("ad")}
    keys = np.array(list(groups))
    bs = []
    for _ in range(boot):
        pick = rng.choice(keys, len(keys))
        bs.append(slope(pd.concat([groups[k] for k in pick])))
    return PriceFit(
        slope(e),
        float(np.quantile(bs, 0.025)),
        float(np.quantile(bs, 0.975)),
        sig(e, "r_a", "r_b"),
        sig(e, "e_a", "e_b"),
        len(e),
    )


def q4(d: dict, seed: int) -> dict:
    q = quarter(d["h"], seed)
    out: dict = {}
    for axis in AXES:
        row = {}
        for tag, seg in (("real", d[axis]), ("shuffled", shuffle_within(d["camp"], d[axis], seed))):
            e = price_cells(halves(cells(d, seg, q)))
            f = price_fit(e)
            row[tag] = {
                "slope": f.slope,
                "ci": [f.lo, f.hi],
                "signal_var_rate": f.signal_rate,
                "signal_var_conv_per_cost": f.signal_eff,
                "cells": f.cells,
                "campaigns": int(e["ad"].nunique()),
                "corr_cost_vs_rate": float(np.corrcoef(e["c_a"], e["r_b"])[0, 1]),
            }
        out[axis] = row
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out", default="cost_results.json")
    ap.add_argument("--warehouse", default=str(get_settings().warehouse_path))
    ap.add_argument("--only", nargs="+", default=["q1", "q2", "q3", "q4"])
    args = ap.parse_args()
    c = duckdb.connect(args.warehouse, read_only=True)
    c.execute("set memory_limit='12GB'")
    d = load(c)
    res: dict = {"campaign_spread": campaign_spread(d)}
    fns = {"q1": q1, "q2": q2, "q3": q3, "q4": q4}
    for name in args.only:
        res[name] = {}
        for s in args.seeds:
            res[name][str(s)] = fns[name](d, s)
            print(f"{name} seed {s} done", flush=True)
    if "q2" in args.only:
        res["q2_min2000"] = {str(s): q2(d, s, 2000) for s in args.seeds[:2]}
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == "__main__":
    main()
