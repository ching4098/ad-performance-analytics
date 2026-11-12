"""Replay 30 days of Criteo Attribution through the engine, one daily export at a time.

Day d's export restates click days d-7..d, as a platform export would: clicks, cost and
impressions for day t, and the conversions attributed to clicks on t that had arrived by
the end of day d. Each day comes in two cuts, totals and by `x_cat6`. The engine ingests
the day, then runs as of that day, so every forecast is made without later data and is
scored once the restated upload 7 days on arrives.

Reads data/derived/criteo_{delivery,conversions}.parquet. Writes a scratch warehouse
data/replay.duckdb (recreated each run) and the scorecard to logs/an/replay_criteo.json.

Usage: python scripts/replay_criteo.py [--days 30] [--derived DIR] [--warehouse FILE]
           [--out FILE] [--ranking remedy=pooled,exposure=delay_adjusted ...]

Each --ranking adds a SegmentRanking built with those fields, and the run uses only those
analyses instead of the default list (scripts/thin_segments.py compares them).
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pandas as pd

from adperf import engine
from adperf.warehouse import connect

ROOT = Path(__file__).resolve().parents[1]
EPOCH = date(2026, 1, 1)
RESTATE_DAYS = 7
BREAKDOWN = engine.Breakdown(("x_cat6",))


def segment_ranking(spec: str) -> engine.SegmentRanking:
    """`remedy=pooled,exposure=delay_adjusted,metric=ctr` -> a SegmentRanking."""
    fields: dict[str, object] = {}
    for part in filter(None, spec.split(",")):
        name, _, value = part.partition("=")
        if name == "metric":
            fields[name] = engine.Metric[value.upper()]
        else:
            fields[name] = value == "true" if name == "drift" else value
    return engine.SegmentRanking(**fields)


def daily_exports(days: int, derived: Path) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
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
    out = []
    for d in range(days + 1):
        window = delivery[(delivery.day >= d - RESTATE_DAYS) & (delivery.day <= d)]
        seen = (
            arrivals[(arrivals.day >= d - RESTATE_DAYS) & (arrivals.day <= d)
                     & (arrivals.conv_day <= d)]
            .groupby(["day", "campaign_id", "seg"], as_index=False)["conversions"].sum()
        )
        cells = window.merge(seen, on=["day", "campaign_id", "seg"], how="left")
        cells["conversions"] = cells["conversions"].fillna(0.0)
        cells = cells.rename(columns={"cost": "spend", "seg": "x_cat6"})
        cells["date"] = [EPOCH + timedelta(days=int(t)) for t in cells["day"]]
        cells = cells.drop(columns="day")
        measures = ["impressions", "clicks", "spend", "conversions"]
        totals = cells.groupby(["date", "campaign_id"], as_index=False)[measures].sum()
        out.append((totals, cells))
    return out


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument("--warehouse", type=Path, default=ROOT / "data" / "replay.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "logs" / "an" / "replay_criteo.json")
    parser.add_argument("--ranking", action="append", default=[], type=segment_ranking)
    args = parser.parse_args()
    analyses = tuple(args.ranking) or engine.ANALYSES

    warehouse = args.warehouse
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    for stale in (warehouse, warehouse.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    con = connect(warehouse)

    days = []
    for d, (totals, by_seg) in enumerate(daily_exports(args.days, args.derived)):
        known = EPOCH + timedelta(days=d)
        started = time.perf_counter()
        for frame, breakdown, name in ((totals, engine.TOTAL, "total"),
                                       (by_seg, BREAKDOWN, "x_cat6")):
            engine.ingest_rows(con, frame, platform="criteo", breakdown=breakdown,
                               known_at=known, source_file=f"criteo_day{d:02d}_{name}")
        report = engine.run(con, as_of=known, analyses=analyses)
        forecasts = [e for e in report.estimates if e.is_prediction]
        ranking = [e for e in report.estimates if e.finding.rank is not None]
        calibrated = [e for e in forecasts if e.calibration.bias != 1 or e.calibration.widen != 1]
        days.append({
            "day": d,
            "as_of": known.isoformat(),
            "forecasts": len(forecasts),
            "forecasts_calibrated": len(calibrated),
            "ranking_answers": len(ranking),
            "ranking_thin": sum(engine.Flag.THIN in e.finding.flags for e in ranking),
            "recommendations": len(report.recommendations),
            "recommendation_ids": [r.recommendation_id for r in report.recommendations],
            "newly_logged": report.newly_logged,
            "unsupported": sorted({f"{c.analysis.title}: {u}" for c in report.capabilities
                                   for u in c.unmet}),
            "seconds": round(time.perf_counter() - started, 2),
        })
        print(json.dumps(days[-1]))

    last = EPOCH + timedelta(days=args.days)
    rerun = engine.run(con, as_of=last, analyses=analyses)
    scorecard = engine.track_record(con, as_of=last)
    rows = [{
        "analysis": str(r.analysis), "stratum": r.stratum, "n": r.n, "nominal": r.nominal,
        "coverage_corrected": r.coverage, "coverage_raw": r.coverage_raw,
        "median_ape_corrected": r.median_ape_corrected, "median_ape_raw": r.median_ape_raw,
        **{f"median_ape_{k}": v for k, v in r.median_ape_baselines.items()},
        **{f"weighted_ape_{k}": v for k, v in r.weighted_ape.items()},
    } for r in scorecard]
    acted = con.execute(
        "SELECT stratum, min(as_of) FROM engine.estimates "
        "WHERE stratum IS NOT NULL AND (cal_bias <> 1 OR cal_widen <> 1) GROUP BY 1 ORDER BY 1"
    ).fetchall()
    result = {
        "epoch": EPOCH.isoformat(),
        "days": days,
        "scorecard": rows,
        "calibration_first_acted": {s: (d - EPOCH).days for s, d in acted},
        "rerun_last_day_newly_logged": rerun.newly_logged,
        "totals": {
            "forecasts": sum(x["forecasts"] for x in days),
            "ranking_answers": sum(x["ranking_answers"] for x in days),
            "ranking_thin": sum(x["ranking_thin"] for x in days),
            "recommendations": sum(x["recommendations"] for x in days),
        },
    }
    con.close()

    print(f"\n{'analysis':<60} {'stratum':<16} {'n':>6} {'cov raw':>8} {'cov corr':>9}   "
          "median APE and weighted APE: corrected / raw / baselines")
    for r in rows:
        baselines = sorted(k.removeprefix("median_ape_") for k in r
                           if k.startswith("median_ape_") and k[11:] not in ("corrected", "raw"))
        methods = ["corrected", "raw", *baselines]
        med = " / ".join(f"{r[f'median_ape_{m}']:.1%}" for m in methods)
        wtd = " / ".join(f"{r[f'weighted_ape_{m}']:.1%}" for m in methods)
        print(f"{r['analysis']:<60} {r['stratum']:<16} {r['n']:>6} {r['coverage_raw']:>8.1%} "
              f"{r['coverage_corrected']:>9.1%}   {med}   {wtd}")
    print(json.dumps(result["totals"]), "calibration first acted:",
          result["calibration_first_acted"])
    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
