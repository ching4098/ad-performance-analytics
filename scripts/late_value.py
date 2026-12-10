from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf.config import get_settings

BUCKETS = ("day 0", "days 1-6", "days 7-29")
LATE = "day 30+"
FOLLOW_UP_DAYS = 30
RESAMPLES = 2000
SEED = 72
MIN_ORDERS = 100
TRIM_Q = 0.99

GA4_ORDERS = """
with users as (
    select user_pseudo_id,
           min(event_date) as cohort,
           min(user_first_touch_ts) as first_touch
    from raw.ga4_events group by 1
),
orders as (
    select transaction_id,
           arg_min(user_pseudo_id, event_ts) as user_pseudo_id,
           min(cast(event_date as date)) as bought,
           max(purchase_revenue_usd) as value
    from raw.ga4_events
    where event_name = 'purchase' and transaction_id is not null
      and transaction_id not in ('', '(not set)')
    group by 1
)
select o.user_pseudo_id as user_id, cast(u.cohort as date) as cohort, o.bought,
       1 as orders, o.value,
       u.first_touch is not null
           and cast(u.first_touch as date) < (select min(cast(event_date as date)) from raw.ga4_events)
           as known_before
from orders o join users u using (user_pseudo_id)
"""

GA360_ORDERS = """
with users as (
    select full_visitor_id,
           min(session_date) as cohort,
           arg_min(visit_number, (session_start, session_key)) as first_visit_number
    from staging.stg_ga360_sessions group by 1
)
select s.full_visitor_id as user_id, u.cohort, s.session_date as bought,
       s.transactions as orders, s.revenue_usd as value,
       u.first_visit_number > 1 as known_before
from staging.stg_ga360_sessions s join users u using (full_visitor_id)
where s.transactions > 0
"""

SOURCES = {"ga4": GA4_ORDERS, "ga360": GA360_ORDERS}
LAST_DAY = {
    "ga4": "select max(cast(event_date as date)) from raw.ga4_events",
    "ga360": "select max(session_date) from staging.stg_ga360_sessions",
}


@dataclass(frozen=True)
class Kept:
    orders: pd.DataFrame
    dropped_no_value: int
    dropped_known_before: int
    dropped_short_follow_up: int
    last_day: str


def bucket(delay: int) -> str:
    assert delay >= 0, "a purchase cannot come before the cohort day"
    if delay == 0:
        return BUCKETS[0]
    if delay <= 6:
        return BUCKETS[1]
    if delay <= 29:
        return BUCKETS[2]
    return LATE


def load(con: duckdb.DuckDBPyConnection, name: str) -> Kept:
    frame = con.execute(SOURCES[name]).df()
    last = pd.Timestamp(con.execute(LAST_DAY[name]).fetchone()[0])
    frame["cohort"] = pd.to_datetime(frame["cohort"])
    frame["bought"] = pd.to_datetime(frame["bought"])
    no_value = int(frame.loc[frame["value"].isna(), "orders"].sum())
    frame = frame[frame["value"].notna()]
    known = int(frame.loc[frame["known_before"], "orders"].sum())
    frame = frame[~frame["known_before"]]
    cutoff = last - pd.Timedelta(days=FOLLOW_UP_DAYS - 1)
    short = int(frame.loc[frame["cohort"] > cutoff, "orders"].sum())
    frame = frame[frame["cohort"] <= cutoff].copy()
    frame["delay"] = (frame["bought"] - frame["cohort"]).dt.days
    frame["bucket"] = [bucket(int(d)) for d in frame["delay"]]
    return Kept(frame.reset_index(drop=True), no_value, known, short, f"{last:%Y-%m-%d}")


def per_user(orders: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, list[str]]:
    names = [*BUCKETS, LATE]
    value = orders.pivot_table(index="user_id", columns="bucket", values="value", aggfunc="sum")
    count = orders.pivot_table(index="user_id", columns="bucket", values="orders", aggfunc="sum")
    value = value.reindex(columns=names).fillna(0.0)
    count = count.reindex(index=value.index, columns=names).fillna(0.0)
    return value.to_numpy(), count.to_numpy(), names


def boot_means(value: np.ndarray, count: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    n = value.shape[0]
    out = np.empty((RESAMPLES, value.shape[1]))
    for i in range(RESAMPLES):
        weights = np.bincount(rng.integers(0, n, n), minlength=n)
        v = weights @ value
        c = weights @ count
        with np.errstate(invalid="ignore", divide="ignore"):
            out[i] = v / c
    return out


def interval(samples: np.ndarray) -> tuple[float, float]:
    low, high = np.nanpercentile(samples, [2.5, 97.5])
    return float(low), float(high)


def overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def share_by(orders: pd.DataFrame, last_bucket: int) -> dict[str, float]:
    within = orders[orders["bucket"] != LATE]
    early = within[within["bucket"].isin(BUCKETS[: last_bucket + 1])]
    return {
        "orders": float(early["orders"].sum() / within["orders"].sum()),
        "revenue": float(early["value"].sum() / within["value"].sum()),
    }


def bucket_means(orders: pd.DataFrame) -> dict[str, dict]:
    value, count, names = per_user(orders)
    boots = boot_means(value, count)
    totals_v, totals_c = value.sum(axis=0), count.sum(axis=0)
    out: dict[str, dict] = {}
    for j, name in enumerate(names):
        rows = orders[orders["bucket"] == name]
        per_order = np.repeat(
            rows["value"].to_numpy() / rows["orders"].to_numpy(), rows["orders"].to_numpy()
        )
        out[name] = {
            "orders": int(totals_c[j]),
            "mean": float(totals_v[j] / totals_c[j]) if totals_c[j] else float("nan"),
            "ci": interval(boots[:, j]) if totals_c[j] else (float("nan"), float("nan")),
            "median": float(np.median(per_order)) if len(per_order) else float("nan"),
        }
    for j, name in enumerate(names[1:], start=1):
        out[name]["ratio_to_day0"] = float(out[name]["mean"] / out[BUCKETS[0]]["mean"])
        out[name]["ratio_ci"] = interval(boots[:, j] / boots[:, 0])
    return out


def trimmed(orders: pd.DataFrame) -> dict[str, float]:
    per_order = orders["value"] / orders["orders"]
    cap = float(per_order.quantile(TRIM_Q))
    kept = orders[per_order <= cap]
    return {
        name: float(
            kept.loc[kept["bucket"] == name, "value"].sum()
            / kept.loc[kept["bucket"] == name, "orders"].sum()
        )
        for name in BUCKETS
    } | {"cap": cap}


def first_orders(orders: pd.DataFrame) -> pd.DataFrame:
    ranked = orders.sort_values(["user_id", "bought"], kind="stable")
    return ranked[ranked.groupby("user_id").cumcount() == 0]


def verdict(means: dict[str, dict]) -> dict:
    thin = [b for b in BUCKETS if means[b]["orders"] < MIN_ORDERS]
    pairs = {
        f"{a} vs {b}": overlap(means[a]["ci"], means[b]["ci"])
        for i, a in enumerate(BUCKETS)
        for b in BUCKETS[i + 1 :]
    }
    if thin:
        return {"result": "inconclusive", "thin_buckets": thin, "overlap": pairs}
    result = "pass" if all(pairs.values()) else "fail"
    return {"result": result, "thin_buckets": thin, "overlap": pairs}


def analyse(con: duckdb.DuckDBPyConnection, name: str) -> dict:
    kept = load(con, name)
    orders = kept.orders
    means = bucket_means(orders)
    return {
        "dataset": name,
        "last_day": kept.last_day,
        "users": int(orders["user_id"].nunique()),
        "orders_kept": int(orders["orders"].sum()),
        "dropped": {
            "no_value": kept.dropped_no_value,
            "known_before": kept.dropped_known_before,
            "short_follow_up": kept.dropped_short_follow_up,
        },
        "means": means,
        "share_by_day0": share_by(orders, 0),
        "share_by_day6": share_by(orders, 1),
        "trimmed": trimmed(orders),
        "first_orders": bucket_means(first_orders(orders)),
        "verdict": verdict(means),
    }


def markdown(results: list[dict]) -> str:
    lines = []
    for r in results:
        lines.append(
            f"### {r['dataset']} (to {r['last_day']}, {r['users']:,} buyers, {r['orders_kept']:,} orders)"
        )
        lines.append("")
        lines.append(
            "| Delay | Orders | Mean value | 95% interval | Median | Ratio to day 0 (95%) |"
        )
        lines.append("|---|---|---|---|---|---|")
        for name in [*BUCKETS, LATE]:
            m = r["means"][name]
            ratio = (
                ""
                if name == BUCKETS[0]
                else f"{m['ratio_to_day0']:.2f} ({m['ratio_ci'][0]:.2f} to {m['ratio_ci'][1]:.2f})"
            )
            lines.append(
                f"| {name} | {m['orders']:,} | ${m['mean']:.2f} | ${m['ci'][0]:.2f} to ${m['ci'][1]:.2f} | ${m['median']:.2f} | {ratio} |"
            )
        lines.append("")
        lines.append(
            f"- Share of 30-day orders and revenue by day 0: {r['share_by_day0']['orders']:.1%} and {r['share_by_day0']['revenue']:.1%}; "
            f"by day 6: {r['share_by_day6']['orders']:.1%} and {r['share_by_day6']['revenue']:.1%}."
        )
        t = r["trimmed"]
        lines.append(
            f"- Without orders above ${t['cap']:.2f} (99th percentile): "
            + ", ".join(f"{b} ${t[b]:.2f}" for b in BUCKETS)
            + "."
        )
        f = r["first_orders"]
        lines.append(
            "- First order per buyer only: "
            + ", ".join(
                f"{b} ${f[b]['mean']:.2f} (${f[b]['ci'][0]:.2f} to ${f[b]['ci'][1]:.2f}, {f[b]['orders']:,})"
                for b in BUCKETS
            )
            + "."
        )
        d = r["dropped"]
        lines.append(
            f"- Left out: {d['no_value']:,} orders with no value, {d['known_before']:,} from users known before the sample, "
            f"{d['short_follow_up']:,} from cohorts without 30 days of follow-up."
        )
        v = r["verdict"]
        lines.append(
            f"- Verdict: **{v['result']}**. Overlap: "
            + ", ".join(f"{k} {'yes' if ok else 'no'}" for k, ok in v["overlap"].items())
            + "."
        )
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mean order value by purchase delay on GA4 and GA360."
    )
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--dataset", choices=sorted(SOURCES), action="append")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    path = args.warehouse or get_settings().warehouse_path
    con = duckdb.connect(str(path), read_only=True)
    results = [analyse(con, name) for name in (args.dataset or sorted(SOURCES))]
    print(json.dumps(results, indent=2, default=str) if args.json else markdown(results))


if __name__ == "__main__":
    main()
