"""What scripts/replay_criteo.py and scripts/replay_ga4.py share: the --ranking and --totals
options, a fresh scratch warehouse, the day loop (ingest a day's export, then run as of
that day), the scorecard rows and the result file."""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Iterable
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

from adperf import engine
from adperf.warehouse import connect

#: One day's upload: the day it was known, and (frame, breakdown, cut name) per cut.
Upload = tuple[date, list[tuple[pd.DataFrame, engine.Breakdown, str]]]


def segment_ranking(spec: str) -> engine.SegmentRanking:
    """`metric=ctr,window_days=14` -> a SegmentRanking."""
    fields: dict[str, object] = {}
    for part in filter(None, spec.split(",")):
        name, _, value = part.partition("=")
        fields[name] = engine.Metric[value.upper()] if name == "metric" else int(value)
    return engine.SegmentRanking(**fields)


def add_ranking_and_totals(parser: argparse.ArgumentParser, totals_help: str) -> None:
    """--ranking (repeatable; replaces the default SegmentRankings) and --totals."""
    parser.add_argument("--ranking", action="append", default=[], type=segment_ranking)
    parser.add_argument("--totals", default="learned", help=totals_help)


def fresh_warehouse(path: Path) -> duckdb.DuckDBPyConnection:
    """A connection to an empty scratch warehouse at `path`, recreated on each run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for stale in (path, path.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    return connect(path)


def replay_days(
    con: duckdb.DuckDBPyConnection,
    uploads: Iterable[Upload],
    analyses: tuple[engine.Analysis, ...],
    *,
    platform: str,
    ingest_seconds: bool = False,
    echo_unsupported: bool = True,
) -> list[dict]:
    """Ingest each day's upload, run as of that day, and return one summary row per day,
    printed as it is made. `ingest_seconds` adds the time spent ingesting to each row;
    `echo_unsupported` prints the unmet requirements too (they are always in the row)."""
    days: list[dict] = []
    for d, (known, cuts) in enumerate(uploads):
        started = time.perf_counter()
        for frame, breakdown, name in cuts:
            engine.ingest_rows(
                con,
                frame,
                platform=platform,
                breakdown=breakdown,
                known_at=known,
                source_file=f"{platform}_day{d:02d}_{name}",
            )
        loaded = time.perf_counter()
        report = engine.run(con, as_of=known, analyses=analyses)
        forecasts = [e for e in report.estimates if e.is_prediction]
        ranking = [e for e in report.estimates if e.finding.rank is not None]
        calibrated = [e for e in forecasts if e.calibration.bias != 1 or e.calibration.widen != 1]
        row = {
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
        }
        if ingest_seconds:
            row["ingest_seconds"] = round(loaded - started, 2)
        row["seconds"] = round(time.perf_counter() - started, 2)
        days.append(row)
        shown = row if echo_unsupported else {k: v for k, v in row.items() if k != "unsupported"}
        print(json.dumps(shown), flush=True)
    return days


def scorecard_rows(con: duckdb.DuckDBPyConnection, last: date) -> list[dict]:
    """The track record as of `last`, one row per analysis and stratum."""
    return [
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
        for r in engine.track_record(con, as_of=last)
    ]


def scorecard_by_size(con: duckdb.DuckDBPyConnection, last: date) -> list[dict]:
    """The track record as of `last`, one row per analysis and band of expected events."""
    return [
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
    ]


def day_totals(days: list[dict]) -> dict:
    """The day rows' counts, summed over the replay."""
    keys = ("forecasts", "ranking_answers", "ranking_thin", "recommendations")
    return {k: sum(x[k] for x in days) for k in keys}


def write_result(result: dict, out: Path) -> None:
    """Print the totals line and write the result as JSON."""
    print(
        json.dumps(result["totals"]), "calibration first acted:", result["calibration_first_acted"]
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
