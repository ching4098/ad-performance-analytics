from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from replay_ga4 import load_events

ROOT = Path(__file__).resolve().parents[1]
EPOCH = date(2026, 1, 1)
AHEAD = 7
Z_CONFIDENT = 1.2816
KEYS = ["day", "metric", "entity", "seg1", "seg2"]


def window_answers(path: Path, epoch: date) -> pd.DataFrame:
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "ledger.duckdb"
        shutil.copy(path, copy)
        con = duckdb.connect(str(copy), read_only=True)
        df = con.execute(
            """SELECT as_of, metric, entity_key AS entity, segment, rank, point, lo, hi,
                      list_contains(flags, 'thin') AS thin
               FROM engine.estimates
               WHERE rank IN (1, 2)"""
        ).df()
        con.close()
    df["day"] = (pd.to_datetime(df["as_of"]).dt.date - epoch).map(lambda d: d.days)
    return df


def leader_pairs(answers: pd.DataFrame) -> pd.DataFrame:
    one = answers[answers["rank"] == 1].drop(columns="rank")
    two = answers[answers["rank"] == 2].drop(columns="rank")
    pairs = one.merge(
        two, on=["day", "metric", "entity"], suffixes=("1", "2"), validate="one_to_one"
    )
    pairs = pairs.rename(columns={"segment1": "seg1", "segment2": "seg2"})
    lower_better = pairs["metric"] == "CPA"
    clear = np.where(lower_better, pairs["hi1"] < pairs["lo2"], pairs["lo1"] > pairs["hi2"])
    return pairs.assign(called=clear & ~(pairs["thin1"] | pairs["thin2"]))


def next_week(derived: Path) -> pd.DataFrame:
    src = duckdb.connect()
    delivery = src.execute(
        f"SELECT day, CAST(campaign_id AS VARCHAR) AS entity, CAST(seg AS VARCHAR) AS seg, "
        f"impressions, clicks, cost FROM '{derived / 'criteo_delivery.parquet'}'"
    ).df()
    conv = src.execute(
        f"SELECT day, CAST(campaign_id AS VARCHAR) AS entity, CAST(seg AS VARCHAR) AS seg, "
        f"sum(conversions) AS conversions FROM '{derived / 'criteo_conversions.parquet'}' "
        f"GROUP BY ALL"
    ).df()
    return delivery.merge(conv, on=["day", "entity", "seg"], how="left").fillna({"conversions": 0})


def ga4_next_week(source: Path) -> tuple[pd.DataFrame, date]:
    first, users, buys = load_events(source)
    late = buys[[(b - c).days <= AHEAD for b, c in zip(buys.bought, buys.cohort, strict=True)]]
    seen = late.groupby(["cohort", "channel", "device"], as_index=False)["conversions"].sum()
    cells = users.merge(seen, on=["cohort", "channel", "device"], how="left").fillna(
        {"conversions": 0.0}
    )
    cells["day"] = [(c - first).days for c in cells["cohort"]]
    cells = cells.rename(columns={"channel": "entity", "device": "seg", "new_users": "clicks"})
    cells = cells.assign(impressions=0.0, cost=0.0)
    cells = cells[cells["day"] <= cells["day"].max() - AHEAD]
    return cells[["day", "entity", "seg", "impressions", "clicks", "cost", "conversions"]], first


def outcomes(pairs: pd.DataFrame, cells: pd.DataFrame) -> pd.DataFrame:
    rows = []
    by_entity = {k: g for k, g in cells.groupby("entity")}
    for p in pairs.itertuples():
        g = by_entity.get(p.entity)
        if g is None:
            rows.append((np.nan, np.nan))
            continue
        week = g[(g["day"] > p.day) & (g["day"] <= p.day + AHEAD)]
        s = week.groupby("seg")[["impressions", "clicks", "cost", "conversions"]].sum()
        if p.seg1 not in s.index or p.seg2 not in s.index:
            rows.append((np.nan, np.nan))
            continue
        a, b = s.loc[p.seg1], s.loc[p.seg2]
        if p.metric == "CTR":
            n1, d1, n2, d2 = a.clicks, a.impressions, b.clicks, b.impressions
        elif p.metric == "CVR":
            n1, d1, n2, d2 = a.conversions, a.clicks, b.conversions, b.clicks
        else:
            if a.conversions <= 0 or b.conversions <= 0:
                rows.append((np.nan, np.nan))
                continue
            gap = np.log(b.cost / b.conversions) - np.log(a.cost / a.conversions)
            rows.append((gap, np.sqrt(1 / a.conversions + 1 / b.conversions)))
            continue
        if d1 <= 0 or d2 <= 0:
            rows.append((np.nan, np.nan))
            continue
        p1, p2 = n1 / d1, n2 / d2
        se = np.sqrt(p1 * (1 - p1) / d1 + p2 * (1 - p2) / d2)
        rows.append((p1 - p2, se))
    gap, se = zip(*rows, strict=True) if rows else ((), ())
    return pairs.assign(gap=gap, se=se)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    z, p = 1.2816, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (round(float(centre - half), 3), round(float(centre + half), 3))


def hold(g: pd.DataFrame) -> dict:
    scored = g.dropna(subset=["gap"])
    scored = scored[scored["gap"] != 0]
    n = len(scored)
    held = int((scored["gap"] > 0).sum())
    wrong = int((scored["gap"] / scored["se"] < -Z_CONFIDENT).sum())
    return {
        "calls": len(g),
        "scored": n,
        "held": held,
        "hold_rate": round(held / n, 3) if n else None,
        "hold_80ci": wilson(held, n),
        "confidently_reversed": wrong,
        "reversal_rate": round(wrong / n, 3) if n else None,
    }


def on_weekly(f: pd.DataFrame) -> pd.DataFrame:
    return f[f["day"] % AHEAD == AHEAD - 1]


def scored_pairs(path: Path, cells: pd.DataFrame, epoch: date) -> pd.DataFrame:
    pairs = leader_pairs(window_answers(path, epoch))
    pairs = pairs[pairs["day"] + AHEAD <= int(cells["day"].max())]
    return outcomes(pairs, cells)


def main() -> dict:
    parser = argparse.ArgumentParser(
        description="Score a replay's leader calls (rank 1 clear of rank 2 under the"
        " non-overlap rule) against the real next 7 days of the Criteo source."
        " Pass `before=<warehouse>` and optionally `after=<warehouse>`."
    )
    parser.add_argument("warehouses", nargs="+")
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument("--source", choices=["criteo", "ga4"], default="criteo")
    parser.add_argument("--ga4-source", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    paths = {k: Path(v) for k, v in (w.split("=", 1) for w in args.warehouses)}
    if args.source == "criteo":
        cells, epoch = next_week(args.derived), EPOCH
    else:
        cells, epoch = ga4_next_week(args.ga4_source)
    frames = {k: scored_pairs(p, cells, epoch) for k, p in paths.items()}
    result: dict = {
        "calls_every_day": {
            k: {
                m: int(g["called"].sum())
                for m, g in leader_pairs(window_answers(p, epoch)).groupby("metric")
            }
            for k, p in paths.items()
        }
    }
    base = frames["before"]
    for metric in [*sorted(base["metric"].unique()), "ALL"]:
        pick = (lambda f: f) if metric == "ALL" else (lambda f, m=metric: f[f["metric"] == m])
        row = {
            "before_all_pairs": len(pick(base)),
            "before_calls": hold(pick(base)[pick(base).called]),
        }
        row["before_calls_weekly"] = hold(on_weekly(pick(base))[on_weekly(pick(base)).called])
        if "after" in frames:
            merged = pick(base).merge(
                pick(frames["after"])[[*KEYS, "called"]], on=KEYS, suffixes=("", "_after")
            )
            kept = merged[merged["called"] & merged["called_after"]]
            removed = merged[merged["called"] & ~merged["called_after"]]
            appeared = merged[~merged["called"] & merged["called_after"]]
            row["after_calls"] = hold(kept)
            row["removed_calls"] = hold(removed)
            row["appeared_calls"] = len(appeared)
            row["after_calls_weekly"] = hold(on_weekly(kept))
            row["removed_calls_weekly"] = hold(on_weekly(removed))
        result[metric] = row
    print(json.dumps(result, indent=1, default=str))
    if args.out:
        args.out.write_text(json.dumps(result, indent=1, default=str))
    return result


if __name__ == "__main__":
    main()
