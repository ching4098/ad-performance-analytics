from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

Z80 = 1.2815515655446004
BUCKETS = (1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 250, 10**9)


def criteo_cells(derived: Path, first: int = 0, last: int = 27) -> pd.DataFrame:
    con = duckdb.connect()
    return con.execute(f"""
        SELECT d.day, d.campaign_id AS campaign, d.seg AS segment, d.cost,
               coalesce(c.conversions, 0) AS conversions
        FROM '{derived / "criteo_delivery.parquet"}' d
        LEFT JOIN (SELECT day, campaign_id, seg, sum(conversions) AS conversions
                   FROM '{derived / "criteo_conversions.parquet"}'
                   WHERE conv_day - day <= 7 GROUP BY ALL) c USING (day, campaign_id, seg)
        WHERE d.day BETWEEN {first} AND {last}
    """).df()


def cpa_spread(cells: pd.DataFrame, half: pd.Series, seed: int = 0) -> pd.DataFrame:
    by = (
        cells.assign(half=half)
        .groupby(["campaign", "segment", "half"])[["cost", "conversions"]]
        .sum()
        .unstack("half")
    )
    by = by[(by["cost"] > 0).all(axis=1)]
    conv = by["conversions"]
    total = conv.sum(axis=1)
    with np.errstate(divide="ignore"):
        log_cpa = np.log(by["cost"]) - np.log(conv)
    ratio = (log_cpa[True] - log_cpa[False]).to_numpy()
    rng = np.random.default_rng(seed)
    rows = []
    for lo, hi in itertools.pairwise(BUCKETS):
        pick = ((total >= lo) & (total < hi)).to_numpy()
        r = ratio[pick]
        r = r[~np.isnan(r)]
        if len(r) < 30:
            rows.append({"from": lo, "to": hi, "cells": len(r)})
            continue

        def rse(x: np.ndarray) -> float:
            q10, q90 = np.quantile(x, [0.1, 0.9])
            return float((q90 - q10) / (2 * Z80) / 2)

        boot = [rse(r[rng.integers(0, len(r), len(r))]) for _ in range(500)]
        rows.append(
            {
                "from": lo,
                "to": hi,
                "cells": len(r),
                "half_without_conversion": float(np.isinf(r).mean()),
                "relative_se": rse(r),
                "relative_se_80": [float(np.quantile(boot, 0.1)), float(np.quantile(boot, 0.9))],
                "poisson_only": float(1 / math.sqrt(np.median(total[pick]))),
            }
        )
    return pd.DataFrame(rows)


def floor_from(spread: pd.DataFrame, limit: float = 0.20) -> int | None:
    judged = spread.dropna(subset=["relative_se"])
    ok = (judged["relative_se"] <= limit).to_numpy()
    for i in range(len(judged)):
        if ok[i:].all():
            return int(judged["from"].iloc[i])
    return None


def floor(args: argparse.Namespace) -> dict:
    cells = criteo_cells(args.derived)
    splits = {
        "alternate_days": cells["day"] % 2 == 1,
        "first_vs_second_fortnight": cells["day"] >= 14,
    }
    out: dict = {"window_days": 28, "cells": int(cells.groupby(["campaign", "segment"]).ngroups)}
    for name, half in splits.items():
        spread = cpa_spread(cells, half)
        upper = spread.assign(
            relative_se=[
                r[1] if isinstance(r, list) else np.nan for r in spread.get("relative_se_80", [])
            ]
        )
        out[name] = {
            "floor": floor_from(spread),
            "floor_if_upper_80": floor_from(upper),
            "buckets": json.loads(spread.to_json(orient="records")),
        }
        print(name, "floor", out[name]["floor"], "(upper 80%:", out[name]["floor_if_upper_80"], ")")
        print(spread.to_string(index=False))
    window = cells.groupby(["campaign", "segment"])["conversions"].sum()
    window = window[cells.groupby(["campaign", "segment"])["cost"].sum() > 0]
    out["share_of_cells_below"] = {
        str(c): float((window < c).mean()) for c in (10, 20, 25, 30, 40, 50, 60)
    }
    out["share_of_conversions_below"] = {
        str(c): float(window[window < c].sum() / window.sum()) for c in (10, 20, 25, 30, 40, 50)
    }
    return out


def ledger(warehouse: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    con = duckdb.connect(str(warehouse), read_only=True)
    est = con.execute("""
        SELECT as_of, analysis, entity_key, segment, metric, rank, raw_point, raw_lo, raw_hi,
               point, lo, hi, flags, t_date_from, t_date_to, stratum, cal_n_scored,
               element_at(baselines, 'naive')[1] AS naive
        FROM engine.estimates WHERE analysis LIKE 'segment_ranking%' ORDER BY as_of
    """).df()
    truth = con.execute("""
        SELECT date, campaign_key AS entity_key, segment, sum(impressions) AS impressions,
               sum(clicks) AS clicks, sum(spend) AS spend, sum(conversions) AS conversions
        FROM (SELECT * FROM engine.observations(DATE 'infinity')
              WHERE breakdown <> '' AND known_at <= date + 7
              QUALIFY row_number() OVER (PARTITION BY platform, account_key, campaign_key,
                                         ad_key, breakdown, segment, date
                                         ORDER BY known_at DESC, _loaded_at DESC) = 1)
        GROUP BY ALL
    """).df()
    con.close()
    first = pd.to_datetime(truth["date"]).min()
    for df, col in ((est, "as_of"), (truth, "date")):
        df["day"] = (pd.to_datetime(df[col]) - first).dt.days
    est["thin"] = est["flags"].map(lambda f: "thin" in list(f))
    return est.drop(columns="flags"), truth


RATES = {
    "CTR": ("clicks", "impressions", False),
    "CVR": ("conversions", "clicks", False),
    "CPA": ("conversions", "spend", True),
}


def _week(truth: pd.DataFrame, day: int, events: str, exposure: str) -> pd.DataFrame:
    week = truth[(truth.day >= day + 1) & (truth.day <= day + 7)]
    return week.groupby(["entity_key", "segment"])[[events, exposure]].sum()


def outcomes(fc: pd.DataFrame, truth: pd.DataFrame, metric: str) -> pd.DataFrame:
    events, exposure, lower = RATES[metric]
    rows = []
    for day, g in fc.groupby("day"):
        nxt = _week(truth, day, events, exposure).rename(columns={events: "N", exposure: "D"})
        rows.append(g.merge(nxt, left_on=["entity_key", "segment"], right_index=True))
    out = pd.concat(rows)
    out = out[(out["N"] > 0) if lower else (out["D"] > 0)].copy()
    out["actual"] = out["D"] / out["N"] if lower else out["N"] / out["D"]
    return out


def recommendation_hits(rk: pd.DataFrame, truth: pd.DataFrame, metric: str) -> dict:
    events, exposure, lower = RATES[metric]
    hits = {"rule": [], "any": []}
    for (day, ent), g in rk[rk["rank"] <= 2].groupby(["day", "entity_key"]):
        if len(g) != 2 or g["thin"].any():
            continue
        first, second = g.sort_values("rank").itertuples()
        clear = first.raw_hi < second.raw_lo if lower else first.raw_lo > second.raw_hi
        nxt = _week(truth[truth.entity_key == ent], day, events, exposure)
        if {(ent, first.segment), (ent, second.segment)} - set(nxt.index):
            continue
        a, b = nxt.loc[(ent, first.segment)], nxt.loc[(ent, second.segment)]
        if a[exposure] <= 0 or b[exposure] <= 0:
            continue
        right = a[events] / a[exposure] > b[events] / b[exposure]
        hits["any"].append(right)
        if clear:
            hits["rule"].append(right)
    return {
        k: {"judged": len(v), "right": float(np.mean(v)) if v else None} for k, v in hits.items()
    }


def picks(rk: pd.DataFrame, truth: pd.DataFrame, metric: str, window: int = 28) -> dict:
    events, exposure, _ = RATES[metric]
    pairs = []
    for day, g in rk.groupby("day"):
        past = truth[(truth.day > day - window) & (truth.day <= day)]
        seg = past.groupby("segment")[[events, exposure]].sum()
        seg = seg[seg[events] >= 30]
        if seg.empty:
            continue
        best = (seg[events] / seg[exposure]).idxmax()
        own = past.groupby("entity_key")[[events, exposure]].sum()
        nxt = _week(truth, day, events, exposure)
        for ent, cells in g[~g["thin"]].groupby("entity_key"):
            pick = cells.sort_values("rank")["segment"].iloc[0]
            if (ent, pick) not in nxt.index or (ent, best) not in nxt.index:
                continue
            p, q = nxt.loc[(ent, pick)], nxt.loc[(ent, best)]
            base = own.loc[ent, events] / own.loc[ent, exposure]
            if p[exposure] <= 0 or q[exposure] <= 0 or not base:
                continue
            pairs.append(
                (
                    p[events] / p[exposure] / base,
                    q[events] / q[exposure] / base,
                    pick == best,
                    best in set(cells["segment"]),
                )
            )
    if not pairs:
        return {"units": 0}

    def lift(rows: list[tuple]) -> dict:
        d = np.array([(a, b) for a, b, *_ in rows])
        rng = np.random.default_rng(0)
        idx = rng.integers(0, len(d), (2000, len(d)))
        boot = d[idx, 0].mean(axis=1) / d[idx, 1].mean(axis=1) - 1
        return {
            "units": len(d),
            "same_pick": int(sum(r[2] for r in rows)),
            "lift": float(d[:, 0].mean() / d[:, 1].mean() - 1),
            "lift_80": [float(np.quantile(boot, 0.1)), float(np.quantile(boot, 0.9))],
        }

    both = [r for r in pairs if r[3]]
    return {**lift(pairs), "global_segment_usable_too": lift(both) if both else {"units": 0}}


def evaluate(name: str, warehouse: Path, last_answer_day: int, last_forecast_day: int) -> dict:
    est, truth = ledger(warehouse)
    metric = est["metric"].iloc[0]
    lower = RATES[metric][2]
    rk = est[est["rank"].notna() & (est["day"] <= last_answer_day)]
    fc = outcomes(
        est[est["t_date_from"].notna() & (est["day"] <= last_forecast_day)], truth, metric
    )
    usable = fc[~fc["thin"]]

    def cov(df: pd.DataFrame, lo: str, hi: str) -> float | None:
        return (
            float(((df[lo] <= df["actual"]) & (df["actual"] <= df[hi])).mean()) if len(df) else None
        )

    def err(df: pd.DataFrame, col: str) -> float | None:
        if not len(df):
            return None
        implied = df["D"] / df[col] if lower else df[col] * df["D"]
        return float((implied - df["N"]).abs().sum() / df["N"].sum())

    def bias(df: pd.DataFrame, col: str) -> float | None:
        implied = df["D"] / df[col] if lower else df[col] * df["D"]
        return float(df["N"].sum() / implied.sum()) if len(df) else None

    def err_gap(df: pd.DataFrame) -> list[float] | None:
        if not len(df):
            return None
        per = (
            df.assign(
                e=((df["D"] / df["point"] if lower else df["point"] * df["D"]) - df["N"]).abs(),
                n=((df["D"] / df["naive"] if lower else df["naive"] * df["D"]) - df["N"]).abs(),
            )
            .groupby(["entity_key", "segment"])[["e", "n", "N"]]
            .sum()
            .to_numpy()
        )
        rng = np.random.default_rng(0)
        idx = rng.integers(0, len(per), (1000, len(per)))
        s = per[idx].sum(axis=1)
        gap = (s[:, 0] - s[:, 1]) / s[:, 2]
        return [float(np.quantile(gap, 0.1)), float(np.quantile(gap, 0.9))]

    acted = fc[fc["cal_n_scored"] > 0]
    return {
        "variant": name,
        "metric": metric,
        "analysis": est["analysis"].iloc[0],
        "answers": len(rk),
        "thin_share": float(rk["thin"].mean()),
        "campaigns_with_a_usable_answer_share": float(
            rk.groupby(["day", "entity_key"])["thin"].min().eq(False).mean()
        ),
        "scored": len(fc),
        "scored_usable": len(usable),
        "coverage_raw": cov(fc, "raw_lo", "raw_hi"),
        "coverage_corrected": cov(fc, "lo", "hi"),
        "coverage_raw_usable": cov(usable, "raw_lo", "raw_hi"),
        "coverage_corrected_usable": cov(usable, "lo", "hi"),
        "calibrated_scored": len(acted),
        "coverage_corrected_after_calibration": cov(acted, "lo", "hi"),
        "coverage_corrected_after_calibration_usable": cov(acted[~acted["thin"]], "lo", "hi"),
        "error_engine": err(fc, "point"),
        "error_naive": err(fc, "naive"),
        "error_engine_usable": err(usable, "point"),
        "error_naive_usable": err(usable, "naive"),
        "error_engine_raw": err(fc, "raw_point"),
        "error_gap_80": err_gap(fc),
        "bias_engine_raw": bias(fc, "raw_point"),
        "bias_engine": bias(fc, "point"),
        "bias_naive": bias(fc, "naive"),
        "recommendation_hits": recommendation_hits(
            rk[rk["day"] <= last_forecast_day], truth, metric
        ),
        "picks": picks(rk[rk["day"] <= last_forecast_day], truth, metric),
    }


def score(args: argparse.Namespace) -> dict:
    out = {}
    for spec in args.variants:
        name, _, path = spec.partition("=")
        out[name] = evaluate(name, Path(path), args.last_answer_day, args.last_forecast_day)
        print(json.dumps(out[name]))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Choose SegmentRanking's default metric and its cost-per-conversion floor"
        " from replays."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser(
        "floor", help="CPA spread between two halves of the Criteo source, by conversions"
    )
    f.add_argument("--derived", type=Path, required=True)
    f.add_argument("--out", type=Path)
    s = sub.add_parser("score", help="score replay warehouses run with --ranking metric=...")
    s.add_argument(
        "--last-answer-day",
        type=int,
        required=True,
        help="last as-of day whose ranking answers count",
    )
    s.add_argument(
        "--last-forecast-day",
        type=int,
        required=True,
        help="last as-of day whose next week has a full truth week",
    )
    s.add_argument("--out", type=Path)
    s.add_argument("variants", nargs="+", help="name=path/to/warehouse.duckdb")
    args = parser.parse_args()
    result = floor(args) if args.cmd == "floor" else score(args)
    if args.out:
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
