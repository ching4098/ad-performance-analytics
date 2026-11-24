"""Score the delay forecast per horizon, age band and cell type from replay outputs.

Input: the --cells parquet that `replay_criteo.py --horizons H --cells PATH` writes, one per
horizon, and the Criteo conversions parquet (for how much of the final count each horizon's
target holds). Prints Markdown tables for docs/findings/2026-11-delay-horizons.md.

Errors, per forecast f and outcome a:
  median APE     median |f - a| / max(a, 1)  (absolute error when a <= 1)
  weighted APE   sum |f - a| / sum a          (volume-weighted)
  campaign APE   the weighted APE after summing f and a per campaign within the band: the
                 fair test for zero-so-far days, where a single day's outcome is mostly 0
                 and any mean forecast loses to "0" on absolute error
  sum ratio      sum f / sum a

Usage: python scripts/delay_horizons.py --cells 7=PATH 14=PATH 30=PATH [--derived DIR]
       (PATH may repeat when one replay ran several horizons)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BANDS = [(0, 0), (1, 1), (2, 2), (3, 6), (7, 13), (14, 29)]
POINTS = ["corrected", "raw", "naive", "pooled_curve", "own_curve"]


def band(age: int) -> str:
    lo, hi = next(b for b in BANDS if b[0] <= age <= b[1])
    return f"{lo}" if lo == hi else f"{lo}-{hi}"


def load(path: Path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    # The candidate runs named their method in the key; the shipped analysis has one.
    df["method"] = df["analysis"].str.extract(r"method=(\w+)")[0].fillna("credibility")
    df["age"] = (pd.to_datetime(df["date"]) - pd.to_datetime(df["as_of"])).dt.days.abs()
    df["band"] = df["age"].map(band)
    df["zero"] = df["stratum"].str.endswith("none_seen")
    df["corrected"], df["raw"] = df["point"], df["raw_point"]
    return df


def errors(g: pd.DataFrame) -> dict:
    a = g["actual"].to_numpy()
    out = {
        "n": len(g),
        "actual": a.sum(),
        "cov_raw": ((g.raw_lo <= a) & (a <= g.raw_hi)).mean(),
        "cov_corr": ((g.lo <= a) & (a <= g.hi)).mean(),
    }
    for p in POINTS:
        f = g[p].to_numpy()
        out[f"med_{p}"] = float(np.median(np.abs(f - a) / np.maximum(a, 1)))
        out[f"w_{p}"] = float(np.abs(f - a).sum() / max(a.sum(), 1))
        out[f"sum_{p}"] = float(f.sum() / max(a.sum(), 1))
        camp = g.groupby("entity_key")[[p, "actual"]].sum()
        out[f"camp_{p}"] = float(
            (camp[p] - camp["actual"]).abs().sum() / max(camp["actual"].sum(), 1)
        )
    return out


def table(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    rows = [
        {**dict(zip(keys, k if isinstance(k, tuple) else (k,), strict=True)), **errors(g)}
        for k, g in df.groupby(keys, sort=False)
    ]
    return pd.DataFrame(rows)


def capture(derived: Path, horizons: list[int]) -> dict[int, float]:
    src = duckdb.connect()
    q = ", ".join(
        f"sum(conversions) FILTER (WHERE conv_day - day <= {h}) / sum(conversions)"
        for h in horizons
    )
    row = src.execute(f"SELECT {q} FROM '{derived / 'criteo_conversions.parquet'}'").fetchone()
    return dict(zip(horizons, (float(x) for x in row), strict=True))


def pct(x: float) -> str:
    return f"{x:.1%}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", nargs="+", required=True, help="H=PATH per horizon")
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    args = parser.parse_args()
    paths = {int(k): Path(v) for k, v in (c.split("=", 1) for c in args.cells)}
    # One file may hold several horizons (a run with --horizons 7,30): keep H's rows.
    frames = [load(p).assign(horizon=h) for h, p in sorted(paths.items())]
    df = pd.concat(
        [
            f[f["analysis"].str.contains(rf"horizon={h}(?!\d)")]
            for f, h in zip(frames, sorted(paths), strict=True)
        ]
    )
    df = df.sort_values(["horizon", "method", "age"])
    print(
        "Share of final (day-60) conversions inside each horizon's target:",
        {h: pct(v) for h, v in capture(args.derived, sorted(paths)).items()},
    )

    print("\n## Method choice: all scored cells, per horizon\n")
    print(
        "| Horizon | Method | Cells | wAPE corrected | wAPE raw | Non-zero wAPE corr / old "
        "| Zero-so-far campaign APE / sum ratio | Coverage corr (non-zero, zero) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for (h, m), g in df.groupby(["horizon", "method"]):
        e, nz, z = errors(g), errors(g[~g.zero]), errors(g[g.zero])
        print(
            f"| {h} | {m} | {e['n']:,} | {pct(e['w_corrected'])} | {pct(e['w_raw'])} "
            f"| {pct(nz['w_corrected'])} / {pct(nz['w_own_curve'])} "
            f"| {pct(z['camp_corrected'])} / {z['sum_corrected']:.2f} "
            f"| {pct(nz['cov_corr'])}, {pct(z['cov_corr'])} |"
        )

    for m in df["method"].unique():
        t = table(df[df.method == m], ["horizon", "band", "zero"])
        print(f"\n## {m}: non-zero cells\n")
        print(
            "| Horizon | Age (days) | n | Cov raw | Cov corr | Median APE corr / raw / naive "
            "/ pooled / old | wAPE corr / raw / naive / pooled / old |"
        )
        print("|---|---|---|---|---|---|---|")
        for r in t[~t.zero].itertuples():
            med = " / ".join(pct(getattr(r, f"med_{p}")) for p in POINTS)
            w = " / ".join(pct(getattr(r, f"w_{p}")) for p in POINTS)
            print(
                f"| {r.horizon} | {r.band} | {r.n:,} | {pct(r.cov_raw)} | {pct(r.cov_corr)} "
                f"| {med} | {w} |"
            )
        print(f"\n## {m}: zero-so-far cells (naive = 0)\n")
        print(
            "| Horizon | Age (days) | n | Outcome sum | Cov raw | Cov corr | Sum ratio corr / "
            "raw | Campaign APE corr / raw / naive | wAPE corr / raw |"
        )
        print("|---|---|---|---|---|---|---|---|---|")
        for r in t[t.zero].itertuples():
            print(
                f"| {r.horizon} | {r.band} | {r.n:,} | {r.actual:,.0f} | {pct(r.cov_raw)} "
                f"| {pct(r.cov_corr)} | {r.sum_corrected:.2f} / {r.sum_raw:.2f} "
                f"| {pct(r.camp_corrected)} / {pct(r.camp_raw)} / {pct(r.camp_naive)} "
                f"| {pct(r.w_corrected)} / {pct(r.w_raw)} |"
            )


if __name__ == "__main__":
    main()
