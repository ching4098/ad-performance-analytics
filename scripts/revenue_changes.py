from __future__ import annotations

import argparse
import json
from datetime import timedelta
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from changes import z_of
from replay_conjura import pick_series

from adperf.config import get_settings
from adperf.engine import change_noise

WINDOW = 7
HISTORY_DAYS = 91
FIRST_END = 13
STEP = 7
MATURE_LAG = 7
MIN_PAIR = 30.0
MAX_P1 = 0.10
MIN_PAIRS = 1000
ENGINE_P1 = 0.102
COPY_TOLERANCE = 0.01
SHIFTS = (1.2, 0.8)
SIZE_EDGES = (100.0, 300.0, 1000.0)
MEASURES = ("purchases", "revenue")


def load(source: Path, series: list[str]) -> pd.DataFrame:
    con = duckdb.connect(str(source), read_only=True)
    con.execute("create temp table pick (series_id varchar)")
    con.executemany("insert into pick values (?)", [(s,) for s in series])
    frame = con.execute("""
        select d.series_id, d.date, d.all_purchases::double as purchases,
               d.net_value::double as revenue
        from staging.stg_conjura_mmm_daily d join pick using (series_id)
        order by 1, 2""").df()
    con.close()
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def wide(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    out = frame.pivot(index="series_id", columns="date", values=column)
    return out.reindex(columns=pd.date_range(out.columns.min(), out.columns.max()))


def size_band(total: float) -> str:
    labels = ("30-100", "100-300", "300-1k", ">= 1k")
    return labels[int(np.searchsorted(SIZE_EDGES, total, side="right"))]


def pairs(frame: pd.DataFrame) -> pd.DataFrame:
    purchases, revenue = wide(frame, "purchases"), wide(frame, "revenue")
    first, last = purchases.columns.min(), purchases.columns.max()
    rows = []
    for end in range(FIRST_END, (last - first).days - MATURE_LAG + 1, STEP):
        cur_to = first + timedelta(days=end)
        cur_from = cur_to - timedelta(days=WINDOW - 1)
        prev_from = cur_from - timedelta(days=WINDOW)
        hist_from = max(prev_from - timedelta(days=HISTORY_DAYS), first)
        hist = slice(hist_from, cur_from - timedelta(days=1))
        span = pd.date_range(prev_from, cur_to)
        if span[0] < first:
            continue
        hist_p = purchases.loc[:, hist]
        active = hist_p.notna().any(axis=1)
        aov = revenue.loc[active, hist].sum(axis=1) / hist_p.loc[active].sum(axis=1)
        aov = aov[np.isfinite(aov) & (aov > 0)]
        units = {
            "purchases": purchases.loc[aov.index],
            "revenue": revenue.loc[aov.index].div(aov, axis=0),
        }
        for measure, values in units.items():
            phi = change_noise._day_dispersion(values.loc[:, hist].fillna(0.0), WINDOW)
            rel = 2 * phi / WINDOW
            window = values.loc[:, span]
            for key, x in window.iterrows():
                x = x.to_numpy()
                if np.isnan(x).any():
                    continue
                rows.append(
                    {
                        "end": end,
                        "series_id": key,
                        "measure": measure,
                        "rel": rel,
                        "a": float(x[0::2].sum()),
                        "b": float(x[1::2].sum()),
                        "prev": float(x[:WINDOW].sum()),
                        "cur": float(x[WINDOW:].sum()),
                    }
                )
    out = pd.DataFrame(rows)
    out["z_placebo"] = z_of(out["a"], out["b"], out["rel"])
    out["z_real"] = z_of(out["prev"], out["cur"], out["rel"])
    for shift in SHIFTS:
        z = z_of(out["a"], out["b"] * shift, out["rel"])
        out[f"found_{shift}"] = (
            (z > change_noise.Z_FLAG) if shift > 1 else (z < -change_noise.Z_FLAG)
        )
    return out


def summarise(out: pd.DataFrame) -> dict:
    result: dict = {}
    for measure in MEASURES:
        d = out[out["measure"] == measure]
        big = d[(d["a"] + d["b"]) >= MIN_PAIR]
        flagged = np.abs(big["z_placebo"]) > change_noise.Z_FLAG
        real = np.abs(d["z_real"]) > change_noise.Z_FLAG
        bands = {}
        for band, g in big.groupby(big[["a", "b"]].sum(axis=1).map(size_band)):
            bands[band] = {
                "n": len(g),
                "p1": float((np.abs(g["z_placebo"]) > change_noise.Z_FLAG).mean()),
                **{f"found_{s}": float(g[f"found_{s}"].mean()) for s in SHIFTS},
            }
        result[measure] = {
            "p1": float(flagged.mean()),
            "p1_n": len(big),
            "real_flag_rate": float(real.mean()),
            "real_n": len(d),
            "median_rel": float(d["rel"].median()),
            **{f"found_{s}": float(big[f"found_{s}"].mean()) for s in SHIFTS},
            "bands": bands,
        }
    copy_ok = abs(result["purchases"]["p1"] - ENGINE_P1) <= COPY_TOLERANCE
    rev = result["revenue"]
    if not copy_ok:
        verdict = "not trusted"
    elif rev["p1_n"] < MIN_PAIRS:
        verdict = "inconclusive"
    else:
        verdict = "pass" if rev["p1"] <= MAX_P1 else "fail"
    return {**result, "copy_reproduces_engine": copy_ok, "verdict": verdict}


def markdown(label: str, s: dict, judged: bool) -> str:
    lines = [f"### {label}", ""]
    lines.append(
        "| Measure | P1 placebo flags | Pairs | Finds +20% | Finds -20% | Real flags | Median rel |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for m in MEASURES:
        r = s[m]
        lines.append(
            f"| {m} | {r['p1']:.1%} | {r['p1_n']:,} | {r['found_1.2']:.1%} | {r['found_0.8']:.1%} "
            f"| {r['real_flag_rate']:.1%} | {r['median_rel']:.4f} |"
        )
    lines.append("")
    for m in MEASURES:
        lines.append(
            f"- {m} by pair size: "
            + "; ".join(
                f"{b}: P1 {v['p1']:.1%}, +20% {v['found_1.2']:.1%}, -20% {v['found_0.8']:.1%} (n {v['n']:,})"
                for b, v in s[m]["bands"].items()
            )
            + "."
        )
    if judged:
        lines.append(
            f"- Offline copy reproduces the engine's purchase P1 ({ENGINE_P1:.1%}) within 1 point: "
            f"{'yes' if s['copy_reproduces_engine'] else 'no'}."
        )
        lines.append(f"- Verdict: **{s['verdict']}**.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Revenue change detection on Conjura.")
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--series", type=int, default=40, help="sample this many series; 0 = all")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    source = args.warehouse or get_settings().warehouse_path
    series = pick_series(source, args.series, args.seed)
    summary = summarise(pairs(load(source, series)))
    judged = args.series == 40 and args.seed == 0
    label = f"{len(series)} series (seed {args.seed})"
    print(json.dumps(summary, indent=2) if args.json else markdown(label, summary, judged))


if __name__ == "__main__":
    main()
