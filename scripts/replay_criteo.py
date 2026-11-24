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
import json
import time
from datetime import date, timedelta
from pathlib import Path

import duckdb

from adperf import engine
from adperf.warehouse import connect

ROOT = Path(__file__).resolve().parents[1]
EPOCH = date(2026, 1, 1)
BREAKDOWN = engine.Breakdown(("x_cat6",))


def segment_ranking(spec: str) -> engine.SegmentRanking:
    """`metric=ctr,window_days=14` -> a SegmentRanking."""
    fields: dict[str, object] = {}
    for part in filter(None, spec.split(",")):
        name, _, value = part.partition("=")
        fields[name] = engine.Metric[value.upper()] if name == "metric" else int(value)
    return engine.SegmentRanking(**fields)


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
    parser.add_argument("--ranking", action="append", default=[], type=segment_ranking)
    parser.add_argument(
        "--totals",
        default="learned",
        help="comma-separated CampaignTotal `together` options, per horizon",
    )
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
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    for stale in (warehouse, warehouse.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    con = connect(warehouse)

    days = []
    for d, (totals, by_seg) in enumerate(daily_exports(args.derived, args.days, args.restate_days)):
        known = EPOCH + timedelta(days=d)
        started = time.perf_counter()
        for frame, breakdown, name in (
            (totals, engine.TOTAL, "total"),
            (by_seg, BREAKDOWN, "x_cat6"),
        ):
            if name in cuts:
                engine.ingest_rows(
                    con,
                    frame,
                    platform="criteo",
                    breakdown=breakdown,
                    known_at=known,
                    source_file=f"criteo_day{d:02d}_{name}",
                )
        loaded = time.perf_counter()
        report = engine.run(con, as_of=known, analyses=analyses)
        forecasts = [e for e in report.estimates if e.is_prediction]
        ranking = [e for e in report.estimates if e.finding.rank is not None]
        calibrated = [e for e in forecasts if e.calibration.bias != 1 or e.calibration.widen != 1]
        days.append(
            {
                "day": d,
                "as_of": known.isoformat(),
                "forecasts": len(forecasts),
                "forecasts_calibrated": len(calibrated),
                "ranking_answers": len(ranking),
                "ranking_thin": sum(engine.Flag.THIN in e.finding.flags for e in ranking),
                "recommendations": len(report.recommendations),
                "newly_logged": report.newly_logged,
                "unsupported": sorted(
                    {f"{c.analysis.title}: {u}" for c in report.capabilities for u in c.unmet}
                ),
                "ingest_seconds": round(loaded - started, 2),
                "seconds": round(time.perf_counter() - started, 2),
            }
        )
        print(json.dumps({k: v for k, v in days[-1].items() if k != "unsupported"}), flush=True)

    last = EPOCH + timedelta(days=args.days)
    rerun = engine.run(con, as_of=last, analyses=analyses)
    scorecard = engine.track_record(con, as_of=last)
    rows = [
        {
            "analysis": str(r.analysis),
            "stratum": r.stratum,
            "n": r.n,
            "nominal": r.nominal,
            "coverage_corrected": r.coverage,
            "coverage_raw": r.coverage_raw,
            "median_ape_corrected": r.median_ape_corrected,
            "median_ape_raw": r.median_ape_raw,
            **{f"median_ape_{k}": v for k, v in r.median_ape_baselines.items()},
            **{f"weighted_ape_{k}": v for k, v in r.weighted_ape.items()},
            "actual_sum": r.actual_sum,
            **{f"forecast_sum_{k}": v for k, v in r.forecast_sum.items()},
        }
        for r in scorecard
    ]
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
        "scorecard_by_size": [
            {
                "analysis": str(r.analysis),
                "size": r.stratum,
                "n": r.n,
                "coverage_corrected": r.coverage,
                "coverage_raw": r.coverage_raw,
                "median_ape_corrected": r.median_ape_corrected,
                "median_ape_raw": r.median_ape_raw,
            }
            for r in engine.track_record(con, as_of=last, by="size")
        ],
        "calibration_first_acted": {f"{a} {s}": (d - EPOCH).days for a, s, d in acted},
        "first_resolvable": {a: (d - EPOCH).days for a, d in first_scored},
        "rerun_last_day_newly_logged": rerun.newly_logged,
        "warehouse_bytes": warehouse.stat().st_size,
        "totals": {
            "forecasts": sum(x["forecasts"] for x in days),
            "ranking_answers": sum(x["ranking_answers"] for x in days),
            "ranking_thin": sum(x["ranking_thin"] for x in days),
            "recommendations": sum(x["recommendations"] for x in days),
            "seconds": round(sum(x["seconds"] for x in days), 1),
        },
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
    print(
        json.dumps(result["totals"]), "calibration first acted:", result["calibration_first_acted"]
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
