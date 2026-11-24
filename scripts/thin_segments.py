"""Compare SegmentRanking remedies for thin cells on Criteo replays.

Each warehouse comes from `scripts/replay_criteo.py --ranking <spec>`. For each, this scores
the logged next-week rate forecasts against the truth (conversions by day 7 after the click,
the same outcome the engine scores), and reports:

  thin        share of ranking answers flagged THIN, by count and by clicks
  recs        recommendations passing the non-overlap rule (daily sum and distinct)
  coverage    of the forecast interval, raw and corrected, against nominal 80%
  posterior   mid-PIT coverage of the ranking posterior itself, given the clicks that came
  error       median absolute error (rate points) and click-weighted error, engine / naive
  picks       next-week rate of per-segment picks vs one global pick

Usage: python scripts/thin_segments.py --derived DIR NAME=WAREHOUSE.duckdb [...] [--out F]

The losing contenders (remedy=pooled|coarse, exposure=raw|matured, drift on the ranking
interval) were SegmentRanking options at commit 91246d0; check it out to replay them.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

EPOCH = pd.Timestamp("2026-01-01")
NOMINAL = 0.8
THIN = 30.0


def truth(derived: Path) -> pd.DataFrame:
    """Per (day, campaign, segment): clicks, impressions, conversions by day 7."""
    con = duckdb.connect()
    return con.execute(f"""
        SELECT d.day, d.campaign_id::VARCHAR AS entity_key, d.seg::VARCHAR AS segment,
               d.clicks, d.impressions, coalesce(c.conversions, 0) AS conversions
        FROM '{derived / "criteo_delivery.parquet"}' d
        LEFT JOIN (SELECT day, campaign_id, seg, sum(conversions) AS conversions
                   FROM '{derived / "criteo_conversions.parquet"}'
                   WHERE conv_day - day <= 7 GROUP BY ALL) c USING (day, campaign_id, seg)
    """).df()


def estimates(warehouse: Path) -> pd.DataFrame:
    con = duckdb.connect(str(warehouse), read_only=True)
    df = con.execute("""
        SELECT as_of, entity_key, segment, metric, rank, raw_point, raw_lo, raw_hi, point, lo,
               hi, flags, evidence, t_date_from, t_date_to, stratum, cal_n_scored,
               element_at(baselines, 'naive')[1] AS naive,
               element_at(baselines, 'segment')[1] AS segment_rate
        FROM engine.estimates ORDER BY as_of
    """).df()
    con.close()
    df["day"] = (pd.to_datetime(df["as_of"]) - EPOCH).dt.days
    df["thin"] = df["flags"].map(lambda f: "thin" in list(f))
    steps = df["evidence"].map(lambda e: {s["code"]: s["values"] for s in json.loads(e)["steps"]})
    df["clicks"] = steps.map(lambda s: s["ranking.cell"]["d"])
    df["a"] = steps.map(lambda s: s.get("ranking.forecast", {}).get("a", np.nan))
    df["b"] = steps.map(lambda s: s.get("ranking.forecast", {}).get("b", np.nan))
    return df.drop(columns=["evidence", "flags"])


def outcomes(fc: pd.DataFrame, t: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Join each forecast to its next-week truth. Forecasts whose week had no exposure drop."""
    num, den = ("clicks", "impressions") if metric == "CTR" else ("conversions", "clicks")
    rows = []
    for day, group in fc.groupby("day"):
        week = t[(t.day >= day + 1) & (t.day <= day + 7)]
        agg = week.groupby(["entity_key", "segment"], as_index=False)[[num, den]].sum()
        agg = agg.rename(columns={num: "N", den: "D"})
        rows.append(group.merge(agg, on=["entity_key", "segment"], how="inner"))
    out = pd.concat(rows)
    out = out[out["D"] > 0].copy()
    out["actual"] = out["N"] / out["D"]
    return out


def _mid_pit(a: float, b: float, n: int, k: int) -> float:
    """P(X < k) + P(X = k) / 2 for X ~ Beta-binomial(n, a, b)."""
    if n > 5000:
        mean = n * a / (a + b)
        sd = math.sqrt(n * a * b * (a + b + n) / ((a + b) ** 2 * (a + b + 1)))
        return 0.5 * (1 + math.erf((k - mean) / (sd * math.sqrt(2))))
    j = np.arange(n)
    step = np.log(n - j) + np.log(j + a) - np.log(j + 1) - np.log(n - j - 1 + b)
    logp = np.concatenate([[0.0], np.cumsum(step)])
    p = np.exp(logp - logp.max())
    p /= p.sum()
    return float(p[:k].sum() + p[k] / 2)


def picks(rk: pd.DataFrame, t: pd.DataFrame, metric: str) -> dict:
    """Per (day, segment): the best non-THIN answer's next-week rate against the rate of
    the one entity with the best smoothed overall rate (30+ events in the window)."""
    num, den = ("clicks", "impressions") if metric == "CTR" else ("conversions", "clicks")
    diffs, same = [], 0
    for day, g in rk.groupby("day"):
        window = t[(t.day > day - 28) & (t.day <= day)]
        ent = window.groupby("entity_key")[[num, den]].sum()
        rate = ent[num].sum() / ent[den].sum()
        ent = ent[ent[num] >= THIN]
        best = ((ent[num] + 10) / (ent[den] + 10 / rate)).idxmax()
        week = t[(t.day >= day + 1) & (t.day <= day + 7)]
        nxt = week.groupby(["entity_key", "segment"])[[num, den]].sum()
        for seg, cells in g.groupby("segment"):
            usable = cells[~cells["thin"]].sort_values("point", ascending=False)
            pick = usable["entity_key"].iloc[0] if len(usable) else best
            if (pick, seg) not in nxt.index or (best, seg) not in nxt.index:
                continue
            p, q = nxt.loc[(pick, seg)], nxt.loc[(best, seg)]
            if p[den] < 1 or q[den] < 1:
                continue
            same += pick == best
            diffs.append((p[num] / p[den], q[num] / q[den]))
    d = np.array(diffs)
    if not len(d):
        return {"units": 0}
    rng = np.random.default_rng(0)
    boot = [np.mean(d[i, 0] - d[i, 1]) for i in rng.integers(0, len(d), (2000, len(d)))]
    return {
        "units": len(d),
        "same_pick": int(same),
        "per_segment_rate": float(d[:, 0].mean()),
        "global_rate": float(d[:, 1].mean()),
        "lift": float(d[:, 0].mean() / d[:, 1].mean() - 1),
        "diff_80ci": [float(np.quantile(boot, 0.1)), float(np.quantile(boot, 0.9))],
        "per_segment_wins": float(np.mean(d[:, 0] > d[:, 1])),
    }


def recommendation_hits(rk: pd.DataFrame, t: pd.DataFrame, metric: str) -> dict:
    """The engine's rule (rank 1's interval wholly above rank 2's, neither THIN), re-derived
    from the logged answers: how often did rank 1 have the higher rate the next week?"""
    num, den = ("clicks", "impressions") if metric == "CTR" else ("conversions", "clicks")
    hits = []
    for (day, seg), g in rk[rk["rank"] <= 2].groupby(["day", "segment"]):
        if len(g) != 2 or g["thin"].any():
            continue
        first, second = g.sort_values("rank").itertuples()
        if first.raw_lo <= second.raw_hi:
            continue
        week = t[(t.day >= day + 1) & (t.day <= day + 7) & (t.segment == seg)]
        nxt = week.groupby("entity_key")[[num, den]].sum()
        if {first.entity_key, second.entity_key} - set(nxt.index):
            continue
        a, b = nxt.loc[first.entity_key], nxt.loc[second.entity_key]
        if a[den] > 0 and b[den] > 0:
            hits.append(a[num] / a[den] > b[num] / b[den])
    return {"judged": len(hits), "rank1_higher_next_week": float(np.mean(hits)) if hits else None}


def evaluate(name: str, warehouse: Path, t: pd.DataFrame) -> dict:
    est = estimates(warehouse)
    replay = json.loads(warehouse.with_suffix(".json").read_text(encoding="utf-8"))
    metric = est["metric"].iloc[0]
    rk = est[est["rank"].notna()]
    # the truth runs to day 30, so only forecasts made by day 23 have a whole week
    fc = outcomes(est[est["t_date_from"].notna() & (est["day"] <= 23)], t, metric)
    usable = fc[~fc["thin"]]
    late = fc[fc["cal_n_scored"] > 0]
    fc["pit"] = [
        _mid_pit(a, b, int(n), int(k))
        for a, b, n, k in zip(fc["a"], fc["b"], fc["D"], fc["N"], strict=True)
    ]
    in_post = fc["pit"].between((1 - NOMINAL) / 2, 1 - (1 - NOMINAL) / 2)

    def cov(df: pd.DataFrame, lo: str, hi: str) -> float:
        return float(((df[lo] <= df["actual"]) & (df["actual"] <= df[hi])).mean())

    def err(df: pd.DataFrame, col: str) -> tuple[float, float]:
        gap = (df[col] - df["actual"]).abs()
        return float(gap.median()), float((gap * df["D"]).sum() / df["N"].sum())

    days = replay["days"]
    return {
        "variant": name,
        "answers": len(rk),
        "thin_share": float(rk["thin"].mean()),
        "thin_click_share": float(rk.loc[rk["thin"], "clicks"].sum() / rk["clicks"].sum()),
        "recs_daily_sum": sum(d["recommendations"] for d in days),
        "recs_distinct": len({r for d in days for r in d["recommendation_ids"]}),
        "scored": len(fc),
        "scored_usable": len(usable),
        "coverage_raw": cov(fc, "raw_lo", "raw_hi"),
        "coverage_corrected": cov(fc, "lo", "hi"),
        "coverage_raw_usable": cov(usable, "raw_lo", "raw_hi"),
        "coverage_corrected_usable": cov(usable, "lo", "hi"),
        "calibrated_scored": len(late),
        "coverage_corrected_after_calibration": cov(late, "lo", "hi") if len(late) else None,
        "coverage_raw_same_rows": cov(late, "raw_lo", "raw_hi") if len(late) else None,
        "posterior_coverage": float(in_post.mean()),
        "posterior_coverage_usable": float(in_post[~fc["thin"]].mean()),
        "posterior_coverage_thin": float(in_post[fc["thin"]].mean()),
        "bias_actual_over_forecast": float(fc["N"].sum() / (fc["raw_point"] * fc["D"]).sum()),
        "error_engine": err(fc, "point"),
        "error_naive": err(fc, "naive"),
        "error_segment": err(fc, "segment_rate"),
        "error_engine_usable": err(usable, "point"),
        "error_naive_usable": err(usable, "naive"),
        "by_stratum": {
            s: {
                "n": len(g),
                "coverage_raw": cov(g, "raw_lo", "raw_hi"),
                "coverage_corrected": cov(g, "lo", "hi"),
            }
            for s, g in fc.groupby("stratum")
        },
        "picks": picks(rk[rk["day"] <= 23], t, metric),
        "recommendation_hits": recommendation_hits(rk[rk["day"] <= 23], t, metric),
    }


def thin_by_window(t: pd.DataFrame, day: int = 30) -> dict[int, float]:
    """Share of campaign x segment cells under 30 conversions, for longer windows."""
    out = {}
    for w in (7, 14, 28):
        cells = (
            t[(t.day > day - w) & (t.day <= day)]
            .groupby(["entity_key", "segment"])[["clicks", "conversions"]]
            .sum()
        )
        cells = cells[cells["clicks"] > 0]
        out[w] = float((cells["conversions"] < THIN).mean())
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--derived", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("variants", nargs="+", help="name=path/to/warehouse.duckdb")
    args = parser.parse_args()
    t = truth(args.derived)
    result = {"thin_by_window_day30": thin_by_window(t)}
    for spec in args.variants:
        name, _, path = spec.partition("=")
        row = evaluate(name, Path(path), t)
        result[name] = row
        print(json.dumps(row))
    print(json.dumps(result["thin_by_window_day30"]))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
