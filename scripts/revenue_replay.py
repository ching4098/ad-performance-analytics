from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from replay_ga4 import CHANNEL
from replay_ga360 import load_sessions

from adperf.config import get_settings

METHODS = ("seen", "order_curve", "value_curve", "value_own")
JUDGED = "value_own"
SHRINK_ORDERS = 50.0
SHARE_FLOOR = 1e-3
MIN_EARLIER = 30
MIN_SCORED = 100
LOW_Q, HIGH_Q = 0.10, 0.90
BAND = (0.75, 0.85)
SIZE_EDGES = (100.0, 1_000.0, 10_000.0)
JUDGED_CELLS = {("ga4", 7), ("ga360", 7), ("ga360", 30)}
REPORTED_AGES = {7: (0, 1, 3, 6), 30: (0, 1, 7, 14, 29)}

GA4_ORDERS = f"""
with u as (
    select user_pseudo_id,
           min(event_date) as cohort,
           first({CHANNEL} order by event_ts, {CHANNEL}, device_category) as channel
    from staging.stg_ga4_events group by 1
),
p as (
    select user_pseudo_id, event_date, purchase_revenue_usd as revenue,
           row_number() over (
               partition by case
                   when transaction_id is null or transaction_id in ('', '(not set)')
                       then user_pseudo_id || '@' || event_ts::varchar
                   else transaction_id end
               order by event_ts, event_date, revenue, user_pseudo_id) as rn
    from staging.stg_ga4_events where event_name = 'purchase'
)
select u.cohort, u.channel, p.event_date as bought,
       count(*)::double as orders, sum(coalesce(p.revenue, 0)) as value
from p join u using (user_pseudo_id) where p.rn = 1
group by 1, 2, 3
"""


@dataclass(frozen=True)
class Arrivals:
    channels: list[str]
    first: pd.Timestamp
    days: int
    value: np.ndarray
    orders: np.ndarray


def ga4(source: Path) -> tuple[pd.Timestamp, pd.Timestamp, pd.DataFrame]:
    con = duckdb.connect(str(source), read_only=True)
    con.execute("set memory_limit='6GB'")
    first, last = con.execute(
        "select min(event_date), max(event_date) from staging.stg_ga4_events"
    ).fetchone()
    frame = con.execute(GA4_ORDERS).df()
    con.close()
    return pd.Timestamp(first), pd.Timestamp(last), frame


def ga360(source: Path) -> tuple[pd.Timestamp, pd.Timestamp, pd.DataFrame]:
    first, _, buys = load_sessions(source)
    con = duckdb.connect(str(source), read_only=True)
    last = con.execute("select max(session_date) from staging.stg_ga360_sessions").fetchone()[0]
    con.close()
    frame = (
        buys.groupby(["cohort", "channel", "bought"], as_index=False)[
            ["conversions", "conversion_value"]
        ]
        .sum()
        .rename(columns={"conversions": "orders", "conversion_value": "value"})
    )
    return pd.Timestamp(first), pd.Timestamp(last), frame


LOADERS: dict[str, Callable[[Path], tuple[pd.Timestamp, pd.Timestamp, pd.DataFrame]]] = {
    "ga4": ga4,
    "ga360": ga360,
}


def arrivals(
    first: pd.Timestamp, last: pd.Timestamp, frame: pd.DataFrame, horizon: int
) -> Arrivals:
    days = (last - first).days + 1
    channels = sorted(frame["channel"].astype(str).unique())
    index = {name: i for i, name in enumerate(channels)}
    cohort = (pd.to_datetime(frame["cohort"]) - first).dt.days.to_numpy()
    delay = (pd.to_datetime(frame["bought"]) - pd.to_datetime(frame["cohort"])).dt.days.to_numpy()
    assert (delay >= 0).all(), "a purchase cannot come before the cohort day"
    channel = np.array([index[str(c)] for c in frame["channel"]])
    value = np.zeros((len(channels), days, horizon + 1))
    orders = np.zeros_like(value)
    keep = delay <= horizon
    np.add.at(value, (channel[keep], cohort[keep], delay[keep]), frame["value"].to_numpy()[keep])
    np.add.at(orders, (channel[keep], cohort[keep], delay[keep]), frame["orders"].to_numpy()[keep])
    return Arrivals(channels, first, days, np.cumsum(value, axis=2), np.cumsum(orders, axis=2))


def shares(arr: Arrivals, horizon: int) -> dict[str, np.ndarray]:
    value_hist = np.cumsum(arr.value, axis=1)
    order_hist = np.cumsum(arr.orders, axis=1)
    pooled_value = value_hist.sum(axis=0)
    pooled_orders = order_hist.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        value_curve = pooled_value[:, :horizon] / pooled_value[:, [horizon]]
        order_curve = pooled_orders[:, :horizon] / pooled_orders[:, [horizon]]
        aov = pooled_value[:, horizon] / pooled_orders[:, horizon]
        k = (SHRINK_ORDERS * aov)[None, :, None]
        own = (value_hist[:, :, :horizon] + k * value_curve[None]) / (
            value_hist[:, :, [horizon]] + k
        )
    return {
        "order_curve": np.clip(np.nan_to_num(order_curve, nan=1.0), SHARE_FLOOR, 1.0),
        "value_curve": np.clip(np.nan_to_num(value_curve, nan=1.0), SHARE_FLOOR, 1.0),
        "value_own": np.clip(np.nan_to_num(own, nan=1.0), SHARE_FLOOR, 1.0),
    }


def forecasts(arr: Arrivals, horizon: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    fitted = shares(arr, horizon)
    totals, cells = [], []
    for d in range(3 * horizon - 1, arr.days - horizon):
        matured = d - horizon
        cohorts = np.arange(d - horizon + 1, d + 1)
        ages = d - cohorts
        seen = arr.value[:, cohorts, ages]
        final = arr.value[:, cohorts, horizon]
        points = {"seen": seen}
        points["order_curve"] = seen / fitted["order_curve"][matured, ages][None, :]
        points["value_curve"] = seen / fitted["value_curve"][matured, ages][None, :]
        points["value_own"] = seen / fitted["value_own"][:, matured, ages]
        for ch, name in enumerate(arr.channels):
            row = {"made": d, "channel": name, "seen": float(seen[ch].sum())}
            row["actual"] = float(final[ch].sum())
            for method in METHODS:
                row[method] = float(points[method][ch].sum())
            totals.append(row)
            for j, age in enumerate(ages):
                cell = {"made": d, "channel": name, "age": int(age), "actual": float(final[ch, j])}
                for method in METHODS:
                    cell[method] = float(points[method][ch, j])
                cells.append(cell)
    return pd.DataFrame(totals), pd.DataFrame(cells)


def ranges(totals: pd.DataFrame, horizon: int) -> pd.DataFrame:
    out = totals.copy()
    for method in METHODS:
        ratio = np.log((out["actual"] + 1.0) / (out[method] + 1.0))
        lows, highs = [], []
        for made in out["made"]:
            earlier = ratio[out["made"] + horizon <= made]
            if len(earlier) < MIN_EARLIER:
                lows.append(np.nan)
                highs.append(np.nan)
                continue
            lows.append(float(np.quantile(earlier, LOW_Q)))
            highs.append(float(np.quantile(earlier, HIGH_Q)))
        point = out[method] + 1.0
        lo = np.maximum(out["seen"], point * np.exp(lows) - 1.0)
        hi = np.maximum(point * np.exp(highs) - 1.0, lo)
        out[f"{method}_lo"], out[f"{method}_hi"] = lo, hi
    return out


def weighted_error(frame: pd.DataFrame, method: str) -> float:
    return float((frame[method] - frame["actual"]).abs().sum() / max(frame["actual"].sum(), 1.0))


def covered(frame: pd.DataFrame, method: str) -> float:
    inside = (frame[f"{method}_lo"] <= frame["actual"] * (1 + 1e-9)) & (
        frame["actual"] <= frame[f"{method}_hi"] * (1 + 1e-9)
    )
    return float(inside.mean())


def size_band(amount: float) -> str:
    labels = ("< $100", "$100-1k", "$1k-10k", ">= $10k")
    return labels[int(np.searchsorted(SIZE_EDGES, amount, side="right"))]


def evaluate(name: str, source: Path, horizon: int) -> dict:
    first, last, frame = LOADERS[name](source)
    arr = arrivals(first, last, frame, horizon)
    totals, cells = forecasts(arr, horizon)
    if totals.empty:
        return {"dataset": name, "horizon": horizon, "scored": 0, "verdict": "not runnable"}
    ranged = ranges(totals, horizon)
    scored = ranged.dropna(subset=[f"{m}_lo" for m in METHODS])
    first_scored = int(scored["made"].min()) if len(scored) else None
    methods = {
        m: {
            "weighted_error": weighted_error(scored, m),
            "sum_ratio": float(scored[m].sum() / max(scored["actual"].sum(), 1.0)),
            "coverage": covered(scored, m),
        }
        for m in METHODS
    }
    bands = {}
    for band, group in scored.groupby(scored["actual"].map(size_band)):
        bands[band] = {"n": len(group), "coverage": covered(group, JUDGED)}
    in_window = cells[cells["made"] >= first_scored] if first_scored is not None else cells
    ages = {}
    for age in REPORTED_AGES[horizon]:
        group = in_window[in_window["age"] == age]
        ages[age] = {
            "n": len(group),
            **{m: weighted_error(group, m) for m in ("seen", "order_curve", JUDGED)},
        }
    judged = (name, horizon) in JUDGED_CELLS
    beats = methods[JUDGED]["weighted_error"] < methods["seen"]["weighted_error"]
    honest = BAND[0] <= methods[JUDGED]["coverage"] <= BAND[1]
    if not judged:
        verdict = "not judged"
    elif len(scored) < MIN_SCORED:
        verdict = "inconclusive"
    else:
        verdict = "pass" if beats and honest else "fail"
    return {
        "dataset": name,
        "horizon": horizon,
        "channels": len(arr.channels),
        "scored": len(scored),
        "first_scored": f"{(first + pd.Timedelta(days=first_scored)):%Y-%m-%d}"
        if first_scored is not None
        else None,
        "methods": methods,
        "bands": bands,
        "ages": ages,
        "beats_seen": beats,
        "coverage_in_band": honest,
        "verdict": verdict,
    }


def markdown(results: list[dict]) -> str:
    lines = []
    for r in results:
        lines.append(f"### {r['dataset']}, {r['horizon']}-day totals")
        lines.append("")
        if not r["scored"]:
            lines.append(f"- No scored totals: {r['verdict']}.")
            lines.append("")
            continue
        lines.append(
            f"{r['scored']:,} totals over {r['channels']} channels, made from {r['first_scored']}."
        )
        lines.append("")
        lines.append("| Method | Weighted error | Sum ratio | 80% coverage |")
        lines.append("|---|---|---|---|")
        for m in METHODS:
            s = r["methods"][m]
            lines.append(
                f"| {m} | {s['weighted_error']:.1%} | {s['sum_ratio']:.3f} | {s['coverage']:.1%} |"
            )
        lines.append("")
        lines.append(
            f"- `{JUDGED}` coverage by actual size: "
            + ", ".join(
                f"{b} {v['coverage']:.1%} (n {v['n']})" for b, v in sorted(r["bands"].items())
            )
            + "."
        )
        lines.append(
            "- Day cells, weighted error by age (seen / order_curve / value_own): "
            + "; ".join(
                f"age {a}: {v['seen']:.1%} / {v['order_curve']:.1%} / {v[JUDGED]:.1%}"
                for a, v in r["ages"].items()
            )
            + "."
        )
        lines.append(
            f"- Verdict: **{r['verdict']}** (beats seen: {'yes' if r['beats_seen'] else 'no'}, "
            f"coverage in 75-85%: {'yes' if r['coverage_in_band'] else 'no'})."
        )
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Replay delay-corrected revenue totals on GA4 and GA360."
    )
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--dataset", choices=sorted(LOADERS), action="append")
    parser.add_argument("--horizon", type=int, choices=(7, 30), action="append")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    source = args.warehouse or get_settings().warehouse_path
    results = [
        evaluate(name, source, h)
        for name in (args.dataset or ["ga360", "ga4"])
        for h in (args.horizon or [7, 30])
    ]
    print(json.dumps(results, indent=2, default=str) if args.json else markdown(results))


if __name__ == "__main__":
    main()
