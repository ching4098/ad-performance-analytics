"""Replay Criteo Attribution through the engine, one daily export at a time.

Day d's export restates click days d-R..d (R = --restate-days), as a platform export
would: clicks, cost and impressions for day t, and the conversions attributed to clicks on t
that had arrived by the end of day d. Clicks stop at day 30 but conversions keep arriving
until day 60, so with --days > 30 the later exports only restate old click days. Each day
comes in the cuts named by --cuts: totals, and by `x_cat6`. The engine ingests the day,
then runs as of that day, so every forecast is made without later data and is scored once
the upload --horizon days on arrives. A forecast at horizon h can only be scored if R >= h.

Reads <derived>/criteo_{delivery,conversions}.parquet. Writes a scratch warehouse (recreated
each run) and the scorecard as JSON.

Usage: python scripts/replay_criteo.py [--days 30] [--restate-days 7] [--horizons 7]
           [--cuts total,x_cat6] [--ranking metric=ctr,window_days=14 ...]
           [--derived DIR] [--warehouse PATH] [--out PATH] [--cells PATH]

Each --ranking replaces the default SegmentRankings with one built from those fields
(scripts/thin_segments.py compares them). `--horizons ""` runs no delay forecast.

Horizon study (docs/findings/2026-11-delay-horizons.md), one run per horizon H:
  python scripts/replay_criteo.py --days 30+H --restate-days H --horizons H --cuts total
           --cells cells-hH.parquet
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import duckdb
from replay_common import (
    add_ranking_and_totals,
    day_totals,
    fresh_warehouse,
    replay_days,
    scorecard_by_size,
    scorecard_rows,
    write_result,
)

from adperf import engine

ROOT = Path(__file__).resolve().parents[1]
EPOCH = date(2026, 1, 1)
BREAKDOWN = engine.Breakdown(("x_cat6",))


def daily_exports(derived: Path, days: int, restate: int):
    """(totals, by x_cat6) for each day 0..days."""
    src = duckdb.connect()
    delivery = src.execute(
        f"SELECT day, campaign_id, seg, impressions, clicks, cost "
        f"FROM '{derived / 'criteo_delivery.parquet'}'"
    ).df()
    arrivals = src.execute(
        f"SELECT day, campaign_id, seg, conv_day, conversions "
        f"FROM '{derived / 'criteo_conversions.parquet'}'"
    ).df()
    for d in range(days + 1):
        window = delivery[(delivery.day >= d - restate) & (delivery.day <= d)]
        seen = (
            arrivals[(arrivals.day >= d - restate) & (arrivals.day <= d) & (arrivals.conv_day <= d)]
            .groupby(["day", "campaign_id", "seg"], as_index=False)["conversions"]
            .sum()
        )
        cells = window.merge(seen, on=["day", "campaign_id", "seg"], how="left")
        cells["conversions"] = cells["conversions"].fillna(0.0)
        cells = cells.rename(columns={"cost": "spend", "seg": "x_cat6"})
        cells["date"] = [EPOCH + timedelta(days=int(t)) for t in cells["day"]]
        cells = cells.drop(columns="day")
        measures = ["impressions", "clicks", "spend", "conversions"]
        totals = cells.groupby(["date", "campaign_id"], as_index=False)[measures].sum()
        yield totals, cells


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30, help="last as-of day")
    parser.add_argument("--restate-days", type=int, default=7)
    parser.add_argument("--horizons", default="7", help="comma-separated delay horizons")
    parser.add_argument("--cuts", default="total,x_cat6")
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument("--warehouse", type=Path, default=ROOT / "data" / "replay.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "logs" / "an" / "replay_criteo.json")
    parser.add_argument(
        "--cells",
        type=Path,
        default=None,
        help="also write each scored delay forecast and its outcome (parquet)",
    )
    add_ranking_and_totals(parser, "comma-separated CampaignTotal `together` options, per horizon")
    args = parser.parse_args()
    horizons = [int(h) for h in args.horizons.split(",") if h]
    if horizons and max(horizons) > args.restate_days:
        parser.error("--restate-days must cover the longest horizon, or it is never scored")
    cuts = set(args.cuts.split(","))
    rankings = tuple(args.ranking) or tuple(
        a for a in engine.ANALYSES if isinstance(a, engine.SegmentRanking)
    )
    analyses = (
        (rankings if "x_cat6" in cuts else ())
        + tuple(engine.DelayForecast(horizon_days=h) for h in horizons)
        + tuple(
            engine.CampaignTotal(engine.DelayForecast(horizon_days=h), together=t)
            for h in horizons
            for t in args.totals.split(",")
            if t
        )
    )

    warehouse = args.warehouse
    con = fresh_warehouse(warehouse)
    uploads = (
        (
            EPOCH + timedelta(days=d),
            [
                cut
                for cut in ((totals, engine.TOTAL, "total"), (by_seg, BREAKDOWN, "x_cat6"))
                if cut[2] in cuts
            ],
        )
        for d, (totals, by_seg) in enumerate(
            daily_exports(args.derived, args.days, args.restate_days)
        )
    )
    days = replay_days(
        con, uploads, analyses, platform="criteo", ingest_seconds=True, echo_unsupported=False
    )

    last = EPOCH + timedelta(days=args.days)
    rerun = engine.run(con, as_of=last, analyses=analyses)
    rows = scorecard_rows(con, last)
    acted = con.execute(
        "SELECT analysis, stratum, min(as_of) FROM engine.estimates "
        "WHERE stratum IS NOT NULL AND (cal_bias <> 1 OR cal_widen <> 1) GROUP BY ALL"
    ).fetchall()
    first_scored = con.execute(
        "SELECT analysis, min(t_resolves_on) FROM engine.estimates "
        "WHERE t_resolves_on IS NOT NULL GROUP BY 1"
    ).fetchall()
    if args.cells:
        # Each scored campaign-total forecast with its outcome: the cell as uploaded on the
        # resolution day (every upload restates the horizon, so that row exists).
        con.execute(f"""
            COPY (
                SELECT e.analysis, e.stratum, e.as_of, e.entity_key, e.t_date_from AS date,
                       e.raw_point, e.raw_lo, e.raw_hi, e.point, e.lo, e.hi,
                       e.baselines['naive'] AS naive, e.baselines['pooled_curve'] AS pooled_curve,
                       e.baselines['own_curve'] AS own_curve, o.conversions AS actual
                FROM engine.estimates e
                JOIN engine.observations o
                  ON o.campaign_key = e.entity_key AND o.date = e.t_date_from
                 AND o.known_at = e.t_resolves_on AND o.breakdown = ''
                WHERE e.t_resolves_on <= DATE '{last.isoformat()}' AND e.breakdown = ''
            ) TO '{args.cells.as_posix()}' (FORMAT parquet)""")
    result = {
        "epoch": EPOCH.isoformat(),
        "args": {k: str(v) for k, v in vars(args).items()},
        "days": days,
        "scorecard": rows,
        "scorecard_by_size": scorecard_by_size(con, last),
        "calibration_first_acted": {f"{a} {s}": (d - EPOCH).days for a, s, d in acted},
        "first_resolvable": {a: (d - EPOCH).days for a, d in first_scored},
        "rerun_last_day_newly_logged": rerun.newly_logged,
        "warehouse_bytes": warehouse.stat().st_size,
        "totals": {**day_totals(days), "seconds": round(sum(x["seconds"] for x in days), 1)},
    }
    con.close()

    print(
        f"\n{'analysis':<60} {'stratum':<17} {'n':>6} {'cov raw':>8} {'cov corr':>9}   "
        "median APE and weighted APE: corrected / raw / baselines"
    )
    for r in rows:
        baselines = sorted(
            k.removeprefix("median_ape_")
            for k in r
            if k.startswith("median_ape_") and k[11:] not in ("corrected", "raw")
        )
        methods = ["corrected", "raw", *baselines]
        med = " / ".join(f"{r[f'median_ape_{m}']:.1%}" for m in methods)
        wtd = " / ".join(f"{r[f'weighted_ape_{m}']:.1%}" for m in methods)
        print(
            f"{r['analysis']:<60} {r['stratum']:<17} {r['n']:>6} {r['coverage_raw']:>8.1%} "
            f"{r['coverage_corrected']:>9.1%}   {med} ({', '.join(baselines)})   {wtd}"
        )
    write_result(result, args.out)
    return result


if __name__ == "__main__":
    main()
