"""Replay the GA360 Merchandise Store sample (a year of sessions) through the engine, one
daily export at a time. The same cohort replay as scripts/replay_ga4.py, on 366 days.

Pass rule, fixed before the first run (stated in docs/findings/2026-11-ga360-replay.md):
  honest ranges    corrected 80% coverage within 75% to 85% in every stratum and every
                   size band with at least 200 scored forecasts, for each scored family
                   (7-day and 30-day delay forecasts, campaign totals). The band under one
                   expected event is reported, not judged: it cannot reach 80% at any length
                   (2026-11-ranges.md).
  beats baselines  reported against the GA4 rule: volume-weighted error of the corrected
                   7-day forecast below both baselines at ages 0 to 3.
  calibration      the day it first acted per stratum; it has settled in a stratum when the
                   median bias and widen of that stratum's forecasts on each of the last 91
                   replay days are within 10% of their value on the last day.

Mapping. Entity ("campaign") = channelGrouping of the user's first session in the sample:
Google's own grouping of source and medium, so no mapping is guessed. Breakdown = device
category of that session. Cohort day t = the user's first session date in the sample.
`clicks` = new users on t, `conversions` = transactions in any session by those users and
`conversion_value` = their revenue, both credited to t and counted only once the session's
date is on or before upload day d. Spend and impressions stay null. Day d's upload restates
cohort days d-R..d (R = --restate-days, default 30, so the 30-day forecast can run) in two
cuts, totals per channel and channel by device.

Usage: python scripts/replay_ga360.py --source WAREHOUSE [--scratch PATH] [--out PATH]
           [--days 365] [--restate-days 30] [--ranking metric=cvr ...]
WAREHOUSE holds staging.stg_ga360_sessions (`adperf fetch/load ga360_sample`, `adperf build`).
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pandas as pd
from replay_common import (
    add_ranking_and_totals,
    day_totals,
    fresh_warehouse,
    replay_days,
    scorecard_by_size,
    scorecard_rows,
    write_result,
)
from replay_ga4 import BREAKDOWN, daily_exports, diagnostics, zero_so_far

from adperf import engine

ROOT = Path(__file__).resolve().parents[1]
SETTLE_DAYS, SETTLE_TOLERANCE = 91, 0.10


def load_sessions(source: Path) -> tuple[date, pd.DataFrame, pd.DataFrame]:
    """(first day, new users per cohort cell, transactions per cohort cell and purchase day)."""
    con = duckdb.connect(str(source), read_only=True)
    con.execute("""
        create temp table u as
        select full_visitor_id,
               min(session_date) as cohort,
               arg_min(channel_grouping, (session_start, session_key)) as channel,
               arg_min(device_category, (session_start, session_key)) as device,
               arg_min(visit_number, (session_start, session_key)) as first_visit_number
        from staging.stg_ga360_sessions group by 1""")
    first = con.execute("select min(session_date) from staging.stg_ga360_sessions").fetchone()[0]
    users = con.execute("""
        select cohort, channel, device, count(*) as new_users,
               count(*) filter (where first_visit_number > 1) as returning
        from u group by 1, 2, 3 order by 1, 2, 3""").df()
    buys = con.execute("""
        select u.cohort, u.channel, u.device, s.session_date as bought,
               sum(s.transactions)::double as conversions,
               sum(s.revenue_usd) as conversion_value
        from staging.stg_ga360_sessions s join u using (full_visitor_id)
        where s.transactions > 0
        group by 1, 2, 3, 4 order by 1, 2, 3, 4""").df()
    con.close()
    for frame, cols in ((users, ["cohort"]), (buys, ["cohort", "bought"])):
        for c in cols:
            frame[c] = pd.to_datetime(frame[c]).dt.date
    return first, users, buys


def delay_profile(buys: pd.DataFrame) -> dict:
    """Share of each cohort month's transactions (within 30 days) seen by age 0, 7 and 30."""
    age = pd.Series([(b - c).days for b, c in zip(buys.bought, buys.cohort, strict=True)])
    month = pd.Series([f"{c:%Y-%m}" for c in buys.cohort])
    conv = buys.conversions.reset_index(drop=True)
    out = {}
    for m, idx in month.groupby(month).groups.items():
        a, n = age[idx], conv[idx]
        in30 = n[a <= 30].sum()
        out[m] = {
            "transactions_all_ages": float(n.sum()),
            "within_30d": float(in30),
            "share_age0_of_30d": round(float(n[a == 0].sum() / in30), 3),
            "share_by7_of_30d": round(float(n[a <= 7].sum() / in30), 3),
        }
    return out


def calibration_path(con: duckdb.DuckDBPyConnection, first: date, last: date) -> dict:
    """Per analysis and stratum: first day calibration acted, and whether it settled."""
    df = con.execute(
        """select analysis, stratum, as_of, median(cal_bias) as bias, median(cal_widen) as widen
           from engine.estimates where stratum is not null and cal_bias is not null
           group by 1, 2, 3 order by 1, 2, 3"""
    ).df()
    df["as_of"] = pd.to_datetime(df["as_of"]).dt.date
    out: dict = {}
    for (analysis, stratum), g in df.groupby(["analysis", "stratum"]):
        acted = g[(g.bias != 1) | (g.widen != 1)]
        tail = g[g.as_of > last - timedelta(days=SETTLE_DAYS)]
        end = g.iloc[-1]
        drift = max(
            float((tail.bias / end.bias - 1).abs().max()),
            float((tail.widen / end.widen - 1).abs().max()),
        )
        monthly = (
            g.assign(month=[f"{d:%Y-%m}" for d in g.as_of])
            .groupby("month")[["bias", "widen"]]
            .median()
            .round(3)
        )
        out.setdefault(analysis, {})[stratum] = {
            "first_acted_day": (acted.as_of.min() - first).days if len(acted) else None,
            "last_day": {"bias": round(float(end.bias), 3), "widen": round(float(end.widen), 3)},
            "tail_days_logged": len(tail),
            "tail_max_rel_change": round(drift, 3),
            "settled": bool(len(tail) >= SETTLE_DAYS // 2 and drift <= SETTLE_TOLERANCE),
            "monthly_median": monthly.to_dict(orient="index"),
        }
    return out


def by_month(con: duckdb.DuckDBPyConnection, last: date) -> list[dict]:
    """Scored forecasts by analysis and month the forecast was made: coverage and error."""
    return (
        con.execute(
            """select e.analysis, strftime(e.as_of, '%Y-%m') as month, count(*) as n,
                      avg((m.actual between e.lo and e.hi)::int) as coverage_corrected,
                      avg((m.actual between e.raw_lo and e.raw_hi)::int) as coverage_raw,
                      sum(abs(e.point - m.actual)) / nullif(sum(m.actual), 0) as wape_corrected,
                      sum(abs(e.baselines['naive'] - m.actual)) / nullif(sum(m.actual), 0)
                          as wape_naive,
                      sum(e.point) / nullif(sum(m.actual), 0) as sum_ratio
               from engine.estimates e
               join (select estimate_id, any_value(actual) as actual from engine.score_memo
                     where actual is not null and resolved_on <= ? group by 1) m
                 using (estimate_id)
               where e.t_resolves_on is not null
               group by 1, 2 order by 1, 2""",
            [last],
        )
        .df()
        .round(4)
        .to_dict(orient="records")
    )


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, default=ROOT / "data" / "replay_ga360.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "logs" / "an" / "replay_ga360.json")
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--restate-days", type=int, default=30)
    add_ranking_and_totals(parser, "comma-separated CampaignTotal `together` options")
    args = parser.parse_args()
    base = (
        (*args.ranking, engine.DelayForecast())
        if args.ranking
        else tuple(a for a in engine.ANALYSES if not isinstance(a, engine.CampaignTotal))
    )
    analyses = base + tuple(engine.CampaignTotal(together=t) for t in args.totals.split(",") if t)

    first, users, buys = load_sessions(args.source)
    exports = daily_exports(
        first, args.days, users.drop(columns="returning"), buys, args.restate_days
    )
    con = fresh_warehouse(args.scratch)
    uploads = (
        (
            first + timedelta(days=d),
            [(totals, engine.TOTAL, "total"), (by_device, BREAKDOWN, "device")],
        )
        for d, (totals, by_device) in enumerate(exports)
    )
    days = replay_days(con, uploads, analyses, platform="ga360", echo_unsupported=False)

    last = first + timedelta(days=args.days)
    rerun = engine.run(con, as_of=last, analyses=analyses)
    caps = engine.capabilities(con, as_of=last)
    rows = scorecard_rows(con, last)
    acted = con.execute(
        "SELECT analysis, stratum, min(as_of) FROM engine.estimates "
        "WHERE stratum IS NOT NULL AND (cal_bias <> 1 OR cal_widen <> 1) "
        "GROUP BY 1, 2 ORDER BY 1, 2"
    ).fetchall()
    result = {
        "first_day": first.isoformat(),
        "days": days,
        "scorecard": rows,
        "scorecard_by_size": scorecard_by_size(con, last),
        "calibration_first_acted": {f"{a} {s}": (d - first).days for a, s, d in acted},
        "calibration_path": calibration_path(con, first, last),
        "by_month": by_month(con, last),
        "capabilities_last_day": [
            {"analysis": c.analysis.title, "supported": c.supported, "unmet": list(c.unmet)}
            for c in caps
        ],
        "zero_so_far": zero_so_far(first, args.days, buys),
        "diagnostics": diagnostics(con, last, buys),
        "delay_profile": delay_profile(buys),
        "data": {
            "new_users": int(users.new_users.sum()),
            "first_seen_returning": int(users.returning.sum()),
            "transactions": float(buys.conversions.sum()),
            "revenue": float(buys.conversion_value.sum()),
            "by_channel": users.groupby("channel")
            .new_users.sum()
            .to_frame()
            .join(buys.groupby("channel")[["conversions", "conversion_value"]].sum())
            .fillna(0)
            .to_dict(orient="index"),
        },
        "rerun_last_day_newly_logged": rerun.newly_logged,
        "totals": day_totals(days),
    }
    con.close()
    write_result(result, args.out)
    return result


if __name__ == "__main__":
    main()
