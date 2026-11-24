"""Judge forecast ranges on replayed ledgers: 80% coverage and error, overall and by size band.

Reads ledgers written by scripts/replay_criteo.py, scripts/replay_ga4.py or scripts/changes.py
(each is copied first, because scoring writes its memo) and prints, per family, the raw and
corrected coverage of every scored forecast, its median and volume-weighted error, and the
same per size band (the engine's bands of expected events). Each argument is NAME=PATH;
families are compared across the named ledgers.

Pass rule, fixed before the runs (docs/findings/2026-11-ranges.md): corrected 80% coverage
within 75% to 85% for segment click-rate forecasts and change-detection next-window
forecasts, overall and in each size band with at least 200 scored forecasts. Error no more
than 1 point worse than before.

Usage: python scripts/ranges.py before=W0.duckdb after=W1.duckdb [--json out.json]
           [--days FROM:TO]   (only forecasts made on replay days FROM..TO)
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf import engine

BAND_EDGES = (1.0, 5.0, 25.0, 100.0, 1000.0)
BAND_NAMES = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")
JUDGED_BAND = 200


def family(analysis: str, metric: str) -> str:
    name = analysis.split("@")[0]
    if name == "segment_ranking":
        return f"segment {metric.lower()}"
    if name == "campaign_total":
        return f"total {metric.lower()}"
    return name


def scored(path: Path) -> pd.DataFrame:
    """Every scored forecast in the ledger at `path`, one row each."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "ledger.duckdb"
        shutil.copy(path, copy)
        con = duckdb.connect(str(copy))
        last = con.execute("SELECT max(known_at) FROM engine.observations").fetchone()[0]
        engine.track_record(con, as_of=last)  # fills engine.score_memo
        df = con.execute(
            """SELECT e.analysis, e.metric, e.stratum, e.events,
                      e.as_of - (SELECT min(date) FROM engine.observations) AS day,
                      e.raw_point, e.raw_lo, e.raw_hi, e.point, e.lo, e.hi, m.actual
               FROM engine.estimates e
               JOIN (SELECT estimate_id, any_value(actual) AS actual FROM engine.score_memo
                     WHERE actual IS NOT NULL AND resolved_on <= ? GROUP BY 1) m
               USING (estimate_id)""",
            [last],
        ).df()
        con.close()
    df["family"] = [family(a, m) for a, m in zip(df.analysis, df.metric, strict=True)]
    idx = np.searchsorted(BAND_EDGES, df["events"].fillna(-1.0).to_numpy(), side="right")
    df["band"] = np.where(df["events"].isna(), "unsized", np.array(BAND_NAMES)[idx])
    return df


def summary(g: pd.DataFrame) -> dict:
    a = g["actual"]
    return {
        "n": len(g),
        "coverage_raw": round(float(((g.raw_lo <= a) & (a <= g.raw_hi)).mean()), 4),
        "coverage": round(float(((g.lo <= a) & (a <= g.hi)).mean()), 4),
        "median_ape": round(float(((g.point - a).abs() / a.clip(lower=1.0)).median()), 4),
        "weighted_ape": round(float((g.point - a).abs().sum() / max(a.sum(), 1.0)), 4),
    }


def judge(df: pd.DataFrame) -> dict:
    out = {}
    for fam, g in df.groupby("family"):
        out[fam] = {"all": summary(g)}
        out[fam].update({f"band {b}": summary(x) for b, x in g.groupby("band")})
        out[fam].update({f"stratum {s}": summary(x) for s, x in g.groupby("stratum")})
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("ledgers", nargs="+", help="NAME=PATH")
    parser.add_argument("--days", default=None, help="FROM:TO, replay days the forecast was made")
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()
    results = {}
    for item in args.ledgers:
        name, _, path = item.partition("=")
        df = scored(Path(path))
        if args.days:
            lo, hi = (int(x) for x in args.days.split(":"))
            df = df[(df.day >= lo) & (df.day <= hi)]
        results[name] = judge(df)
    families = sorted({f for r in results.values() for f in r})
    for fam in families:
        print(f"\n{fam}")
        rows = sorted({k for r in results.values() for k in r.get(fam, {})})
        for row in rows:
            cells = []
            for name, r in results.items():
                s = r.get(fam, {}).get(row)
                if s is None:
                    cells.append(f"{name}: -")
                    continue
                judged = row == "all" or (row.startswith("band") and s["n"] >= JUDGED_BAND)
                mark = "" if not judged else (" ok" if 0.75 <= s["coverage"] <= 0.85 else " FAIL")
                cells.append(
                    f"{name}: n={s['n']} raw {s['coverage_raw']:.1%} corr {s['coverage']:.1%}"
                    f"{mark} med {s['median_ape']:.2%} wtd {s['weighted_ape']:.2%}"
                )
            print(f"  {row:<28} " + " | ".join(cells))
    if args.json:
        args.json.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
