"""Replay the GA4 Merchandise Store sample through the engine, one daily export at a time.

Pass/fail criteria, fixed before the first run (they are stated in the findings too):
  honest ranges    corrected 80% coverage within 5 points of 80% at every age with at
                   least 100 scored forecasts; ages with fewer are reported, not judged.
  beats baselines  volume-weighted error of the corrected forecast below both baselines
                   ("seen so far" and the pooled curve) at ages 0 to 3, and no more than
                   1 point above either at ages 4 to 6.
  self-correction  calibration acts at some age, and where it acts the corrected coverage
                   is closer to 80% than the raw coverage.

Mapping. Entity ("campaign") = first-touch channel (CHANNEL in scripts/ga4.py). Breakdown
= device_category of the user's first event. A user's cohort day t is the day they were
first seen. `clicks` = new users on cohort day t, `conversions` = distinct transactions by
those users and `conversion_value` = their revenue, both credited to t and counted only
if they happened by upload day d. Spend and impressions stay null. Day d's upload
restates cohort days d-R..d (R = --restate-days, default 7) in two cuts, totals per
channel and channel by device.

Usage: python scripts/replay_ga4.py [--source PATH] [--scratch PATH] [--out PATH]
           [--ranking metric=cvr ...]

Each --ranking replaces the default SegmentRanking, as in scripts/replay_criteo.py.
           [--days 91] [--restate-days 7]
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
from adperf.config import get_settings
from adperf.warehouse import connect

ROOT = Path(__file__).resolve().parents[1]
HORIZON = 7  # the early delay horizon, which the diagnostics below study
BREAKDOWN = engine.Breakdown(("device",))
CHANNEL = """case
    when traffic_medium = 'cpc' then 'paid search'
    when traffic_medium = 'organic' then 'organic search'
    when traffic_medium = '(none)' then 'direct'
    when traffic_medium = 'referral' then 'referral'
    when traffic_medium = '(data deleted)' then 'deleted'
    else 'other' end"""


def segment_ranking(spec: str) -> engine.SegmentRanking:
    """`metric=cvr,window_days=14` -> a SegmentRanking."""
    fields: dict[str, object] = {}
    for part in filter(None, spec.split(",")):
        name, _, value = part.partition("=")
        fields[name] = engine.Metric[value.upper()] if name == "metric" else int(value)
    return engine.SegmentRanking(**fields)


def load_events(source: Path) -> tuple[date, pd.DataFrame, pd.DataFrame]:
    """(first day, new users per cohort cell, transactions per cohort cell and purchase day)."""
    con = duckdb.connect(str(source), read_only=True)
    con.execute("set memory_limit='6GB'")
    con.execute(f"""
        create temp table u as
        select user_pseudo_id,
               min(event_date) as cohort,
               arg_min({CHANNEL}, event_ts) as channel,
               arg_min(device_category, event_ts) as device
        from staging.stg_ga4_events group by 1""")
    first = con.execute("select min(event_date) from staging.stg_ga4_events").fetchone()[0]
    users = con.execute("""
        select cohort, channel, device as device, count(*) as new_users
        from u group by 1, 2, 3""").df()
    buys = con.execute("""
        with p as (
            select user_pseudo_id, event_date, purchase_revenue_usd as revenue,
                   row_number() over (
                       partition by coalesce(transaction_id, user_pseudo_id || event_ts::varchar)
                       order by event_ts) as rn
            from staging.stg_ga4_events where event_name = 'purchase')
        select u.cohort, u.channel, u.device as device, p.event_date as bought,
               count(*) as conversions, sum(coalesce(p.revenue, 0)) as conversion_value
        from p join u using (user_pseudo_id) where p.rn = 1 group by 1, 2, 3, 4""").df()
    con.close()
    for frame, cols in ((users, ["cohort"]), (buys, ["cohort", "bought"])):
        for c in cols:
            frame[c] = pd.to_datetime(frame[c]).dt.date
    return first, users, buys


def daily_exports(first: date, days: int, users: pd.DataFrame, buys: pd.DataFrame, restate: int):
    """(totals, by device) for upload days 0..days, as a platform export would restate them."""
    keys = ["cohort", "channel", "device"]
    out = []
    for d in range(days + 1):
        today = first + timedelta(days=d)
        lo = today - timedelta(days=restate)
        window = users[(users.cohort >= lo) & (users.cohort <= today)]
        seen = (
            buys[(buys.cohort >= lo) & (buys.cohort <= today) & (buys.bought <= today)]
            .groupby(keys, as_index=False)[["conversions", "conversion_value"]]
            .sum()
        )
        cells = window.merge(seen, on=keys, how="left").fillna(
            {"conversions": 0.0, "conversion_value": 0.0}
        )
        cells = cells.rename(
            columns={"cohort": "date", "channel": "campaign_id", "new_users": "clicks"}
        )
        totals = cells.groupby(["date", "campaign_id"], as_index=False)[
            ["clicks", "conversions", "conversion_value"]
        ].sum()
        out.append((totals, cells))
    return out


def zero_so_far(first: date, days: int, buys: pd.DataFrame) -> dict:
    """Channel-days the delay forecast skips (nothing converted yet) that did convert by day 7."""
    per = buys.groupby(["cohort", "channel", "bought"], as_index=False)["conversions"].sum()
    per["age"] = [(b - c).days for b, c in zip(per.bought, per.cohort, strict=True)]
    per["day"] = [(c - first).days for c in per.cohort]
    grid = pd.DataFrame(
        [(t, ch) for t in range(days - HORIZON + 1) for ch in per.channel.unique()],
        columns=["day", "channel"],
    )

    def by_age(limit: int, name: str) -> pd.Series:
        s = per[per.age <= limit].groupby(["day", "channel"])["conversions"].sum()
        return s.rename(name)

    final = by_age(HORIZON, "final")
    out = {}
    for age in range(HORIZON):
        g = grid.merge(final, left_on=["day", "channel"], right_index=True, how="left")
        g = g.merge(
            by_age(age, "seen"), left_on=["day", "channel"], right_index=True, how="left"
        ).fillna({"final": 0.0, "seen": 0.0})
        skipped = g[(g.seen == 0) & (g.final > 0)]
        out[age] = {
            "channel_days_with_final_conversions": int((g.final > 0).sum()),
            "skipped_zero_seen": len(skipped),
            "skipped_final_conversions": float(skipped.final.sum()),
            "all_final_conversions": float(g.final.sum()),
        }
    return out


def diagnostics(con: duckdb.DuckDBPyConnection, last: date, buys: pd.DataFrame) -> dict:
    """What sits behind the scorecard: bias, cell size, and calibrated-only forecasts.

    Reads the logged forecasts and scores them against the source data directly: the actual
    for cohort day t is the channel's transactions by t + 7 days, the value the day-(t+7)
    upload restates.
    """
    est = con.execute(
        """select estimate_id as id, entity_key as channel, t_date_from as cohort,
                  stratum as age, raw_point as raw, point as corrected, raw_lo, raw_hi, lo, hi,
                  baselines['naive'] as naive, baselines['pooled_curve'] as pooled,
                  cal_bias, cal_widen
           from engine.estimates
           where analysis = 'delay_forecast@2[horizon=7]' and t_resolves_on <= ?""",
        [last],
    ).df()
    est["cohort"] = pd.to_datetime(est["cohort"]).dt.date
    late = buys[[(b - c).days <= HORIZON for b, c in zip(buys.bought, buys.cohort, strict=True)]]
    actual = late.groupby(["channel", "cohort"])["conversions"].sum().rename("actual")
    df = est.merge(actual, left_on=["channel", "cohort"], right_index=True)
    df["cov"] = (df.lo <= df.actual) & (df.actual <= df.hi)
    df["cov_raw"] = (df.raw_lo <= df.actual) & (df.actual <= df.raw_hi)
    df["acted"] = (df.cal_bias != 1) | (df.cal_widen != 1)
    df["size"] = pd.cut(
        df.actual, [0, 2, 5, 10, 25, 1e9], labels=["1-2", "3-5", "6-10", "11-25", ">25"]
    )
    methods = ("corrected", "raw", "naive", "pooled")

    def wape(x: pd.DataFrame) -> dict:
        return {m: round(float((x[m] - x.actual).abs().sum() / x.actual.sum()), 4) for m in methods}

    def bias(x: pd.DataFrame) -> dict:
        return {m: round(float(x[m].sum() / x.actual.sum() - 1), 4) for m in methods}

    return {
        "bias_by_age": {a: bias(g) for a, g in df.groupby("age")},
        "by_channel": {
            c: {
                "n": len(g),
                "actual": float(g.actual.sum()),
                "bias": bias(g),
                "coverage_corrected": round(float(g["cov"].mean()), 3),
            }
            for c, g in df.groupby("channel")
        },
        "by_size": {
            s: {
                "n": len(g),
                "coverage_corrected": round(float(g["cov"].mean()), 3),
                "coverage_raw": round(float(g.cov_raw.mean()), 3),
            }
            for s, g in df.groupby("size", observed=True)
        },
        "by_size_age0": {
            s: {
                "n": len(g),
                "coverage_raw": round(float(g.cov_raw.mean()), 3),
                "weighted_ape": wape(g),
            }
            for s, g in df[df.age == "age=0d"].groupby("size", observed=True)
        },
        "calibrated_only": {
            a: {
                "n": len(g),
                "coverage_raw": round(float(g.cov_raw.mean()), 3),
                "coverage_corrected": round(float(g["cov"].mean()), 3),
                "weighted_ape": wape(g),
            }
            for a, g in [*df[df.acted].groupby("age"), ("all", df[df.acted])]
        },
        "uncalibrated_only": {
            "n": int((~df.acted).sum()),
            "coverage_raw": round(float(df[~df.acted].cov_raw.mean()), 3),
            "weighted_ape": wape(df[~df.acted]),
        },
    }


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=get_settings().warehouse_path)
    parser.add_argument("--scratch", type=Path, default=ROOT / "data" / "replay_ga4.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "logs" / "an" / "replay_ga4.json")
    parser.add_argument("--days", type=int, default=91)
    parser.add_argument("--ranking", action="append", default=[], type=segment_ranking)
    parser.add_argument(
        "--totals", default="learned", help="comma-separated CampaignTotal `together` options"
    )
    parser.add_argument(
        "--restate-days",
        type=int,
        default=7,
        help="days each upload restates; 30 lets the 30-day forecast run",
    )
    args = parser.parse_args()
    base = (
        (*args.ranking, engine.DelayForecast())
        if args.ranking
        else tuple(a for a in engine.ANALYSES if not isinstance(a, engine.CampaignTotal))
    )
    analyses = base + tuple(engine.CampaignTotal(together=t) for t in args.totals.split(",") if t)

    first, users, buys = load_events(args.source)
    exports = daily_exports(first, args.days, users, buys, args.restate_days)
    args.scratch.parent.mkdir(parents=True, exist_ok=True)
    for stale in (args.scratch, args.scratch.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    con = connect(args.scratch)

    days = []
    for d, (totals, by_device) in enumerate(exports):
        known = first + timedelta(days=d)
        started = time.perf_counter()
        for frame, breakdown, name in (
            (totals, engine.TOTAL, "total"),
            (by_device, BREAKDOWN, "device"),
        ):
            engine.ingest_rows(
                con,
                frame,
                platform="ga4",
                breakdown=breakdown,
                known_at=known,
                source_file=f"ga4_day{d:02d}_{name}",
            )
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
                "seconds": round(time.perf_counter() - started, 2),
            }
        )
        print(json.dumps(days[-1]))

    last = first + timedelta(days=args.days)
    rerun = engine.run(con, as_of=last, analyses=analyses)
    caps = engine.capabilities(con, as_of=last)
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
        "SELECT stratum, min(as_of) FROM engine.estimates "
        "WHERE stratum IS NOT NULL AND (cal_bias <> 1 OR cal_widen <> 1) GROUP BY 1 ORDER BY 1"
    ).fetchall()
    result = {
        "first_day": first.isoformat(),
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
        "calibration_first_acted": {s: (d - first).days for s, d in acted},
        "capabilities_last_day": [
            {"analysis": c.analysis.title, "supported": c.supported, "unmet": list(c.unmet)}
            for c in caps
        ],
        "zero_so_far": zero_so_far(first, args.days, buys),
        "diagnostics": diagnostics(con, last, buys),
        "data": {
            "new_users": int(users.new_users.sum()),
            "transactions": int(buys.conversions.sum()),
            "revenue": float(buys.conversion_value.sum()),
        },
        "rerun_last_day_newly_logged": rerun.newly_logged,
        "totals": {
            "forecasts": sum(x["forecasts"] for x in days),
            "ranking_answers": sum(x["ranking_answers"] for x in days),
            "ranking_thin": sum(x["ranking_thin"] for x in days),
            "recommendations": sum(x["recommendations"] for x in days),
        },
    }
    con.close()

    methods = ("corrected", "raw", "naive", "pooled_curve")
    print(
        f"\n{'delay forecast':<30} {'stratum':<17} {'n':>6} {'cov raw':>8} {'cov corr':>9}   "
        "median APE corr/raw/naive/pooled   weighted APE corr/raw/naive/pooled"
    )
    for r in rows:
        med = " / ".join(f"{r[f'median_ape_{m}']:.1%}" for m in methods if f"median_ape_{m}" in r)
        wtd = " / ".join(
            f"{r[f'weighted_ape_{m}']:.1%}" for m in methods if f"weighted_ape_{m}" in r
        )
        print(
            f"{r['analysis'][:24]:<24} {r['stratum']:<20} {r['n']:>6} {r['coverage_raw']:>8.1%} "
            f"{r['coverage_corrected']:>9.1%}   {med}   {wtd}"
        )
    print(
        json.dumps(result["totals"]), "calibration first acted:", result["calibration_first_acted"]
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
