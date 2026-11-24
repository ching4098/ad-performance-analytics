"""Replay the Conjura multi-region MMM dataset through the engine, one daily upload at a time.

The collection system behind the dataset is not named by its publisher. Every number this
script reports comes from the file as published; nothing is injected, scaled or guessed.

Mapping (docs/findings/2026-11-conjura-replay.md gives the reasons):
  entity      one MMM series = a brand in one territory, or its "All Territories" roll-up.
              account_id = campaign_id = the series id, so the engine never adds a roll-up
              to its own countries, or one currency to another.
  total cut   spend, clicks, impressions = the sum over the series' paid channels that day;
              conversions = ALL_PURCHASES; conversion_value = merchandise value after
              discount (ALL_PURCHASES_ORIGINAL_PRICE - ALL_PURCHASES_GROSS_DISCOUNT).
  channel cut (`x_channel`) spend, clicks, impressions per paid channel. No conversions:
              purchases are per brand, and are never split across channels here.
  uploads     the numbers are final when published. Day d's upload restates days d-R..d
              (R = --restate-days, default 7) with those same final values, so a day has a
              version at every age up to R and the engine's maturity rules can read it. With
              R = 0 each day is uploaded once.

Pass rules, fixed before the first run (the same bands as the earlier findings):
  delay forecast    corrected 80% coverage within 75% to 85% at every age with 100+ scored
                    forecasts; corrected volume-weighted error below both baselines at ages
                    0 to 3; calibration, where it acts, moves coverage toward 80%.
  segment click rate / change next-window ranges
                    corrected 80% coverage within 75% to 85%, overall and in each size band
                    with 200+ scored forecasts.
  change detection  P1 placebo flags at most 10%; P2 flags that persist at least 75%;
                    P3 traffic-confirmed shifts (clicks moved 25%+, 100+ matured purchases)
                    flagged in the clicks' direction at least 50%; P4 early calls agreeing
                    with the matured call at least 90%; P5a segment named early = named once
                    matured at least 80%; P5b named segment's own move persists at least 70%.

Usage:
  python scripts/replay_conjura.py replay  [--series N] [--seed 0] [--restate-days 7] ...
  python scripts/replay_conjura.py changes [--series N] [--seed 0] [--step 7] [--lags 0,7] ...
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import time
from datetime import date, timedelta
from pathlib import Path

import duckdb
import numpy as np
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

from adperf import engine
from adperf.config import get_settings

ROOT = Path(__file__).resolve().parents[1]
PLATFORM = "conjura"
CHANNEL = engine.Breakdown(("x_channel",))
MEASURES = ["spend", "clicks", "impressions"]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def pick_series(source: Path, n: int | None, seed: int) -> list[str]:
    """All series ids, or `n` of them drawn at random with `seed` from the sorted list."""
    con = duckdb.connect(str(source), read_only=True)
    ids = [
        r[0]
        for r in con.execute(
            "select distinct series_id from staging.stg_conjura_mmm_daily order by 1"
        ).fetchall()
    ]
    con.close()
    return sorted(random.Random(seed).sample(ids, n)) if n and n < len(ids) else ids


def load_cuts(source: Path, series: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(total cut, channel cut) for the series, as engine rows keyed by date."""
    con = duckdb.connect(str(source), read_only=True)
    con.execute("create temp table pick (series_id varchar)")
    con.executemany("insert into pick values (?)", [(s,) for s in series])
    channel = con.execute("""
        select c.series_id as campaign_id, c.series_id as account_id, c.date, c.currency,
               c.channel as x_channel, c.spend, c.clicks, c.impressions
        from staging.stg_conjura_mmm_channel c join pick using (series_id)
        order by 1, 3, 5""").df()
    total = con.execute("""
        select d.series_id as campaign_id, d.series_id as account_id,
               d.territory || ' / brand ' || left(d.brand_id, 8) as campaign_name,
               d.date, d.currency, s.spend, s.clicks, s.impressions,
               d.all_purchases as conversions, d.net_value as conversion_value
        from staging.stg_conjura_mmm_daily d join pick using (series_id)
        left join (
            select series_id, date, sum(spend) as spend, sum(clicks) as clicks,
                   sum(impressions) as impressions
            from staging.stg_conjura_mmm_channel group by 1, 2) s using (series_id, date)
        order by 1, 4""").df()
    con.close()
    for f in (total, channel):
        f["date"] = pd.to_datetime(f["date"]).dt.date
    return total, channel


def uploads(total: pd.DataFrame, channel: pd.DataFrame, restate: int, last: date | None = None):
    """Day d's upload: dates d-restate..d of both cuts, at their final values."""
    first = min(total["date"])
    last = last or max(total["date"])
    by_t = dict(tuple(total.groupby("date")))
    by_c = dict(tuple(channel.groupby("date")))
    empty_t, empty_c = total.iloc[:0], channel.iloc[:0]
    for d in range((last - first).days + 1):
        today = first + timedelta(days=d)
        days = [today - timedelta(days=k) for k in range(restate, -1, -1)]
        t = pd.concat([by_t.get(x, empty_t) for x in days], ignore_index=True)
        c = pd.concat([by_c.get(x, empty_c) for x in days], ignore_index=True)
        yield today, [(t, engine.TOTAL, "total"), (c, CHANNEL, "channel")]


def ingest(con: duckdb.DuckDBPyConnection, day_uploads) -> None:
    for d, (known, cuts) in enumerate(day_uploads):
        for frame, breakdown, name in cuts:
            if not frame.empty:
                engine.ingest_rows(
                    con,
                    frame,
                    platform=PLATFORM,
                    breakdown=breakdown,
                    known_at=known,
                    source_file=f"{PLATFORM}_day{d:04d}_{name}",
                )


# ------------------------------------------------------------------------------ replay


def run_replay(args: argparse.Namespace, series: list[str]) -> dict:
    total, channel = load_cuts(args.source, series)
    base = (
        (*args.ranking, engine.DelayForecast())
        if args.ranking
        else tuple(a for a in engine.ANALYSES if not isinstance(a, engine.CampaignTotal))
    )
    analyses = base + tuple(engine.CampaignTotal(together=t) for t in args.totals.split(",") if t)
    first = min(total["date"])
    last = (
        min(max(total["date"]), first + timedelta(days=args.days))
        if args.days
        else max(total["date"])
    )
    con = fresh_warehouse(args.scratch)
    days = replay_days(
        con,
        uploads(total, channel, args.restate_days, last),
        analyses,
        platform=PLATFORM,
        ingest_seconds=True,
        echo_unsupported=False,
    )
    rows = scorecard_rows(con, last)
    acted = con.execute(
        "SELECT analysis, stratum, min(as_of) FROM engine.estimates "
        "WHERE stratum IS NOT NULL AND (cal_bias <> 1 OR cal_widen <> 1) GROUP BY 1, 2 ORDER BY 1, 2"
    ).fetchall()
    result = {
        "first_day": first.isoformat(),
        "last_day": last.isoformat(),
        "series": len(series),
        "restate_days": args.restate_days,
        "days": days,
        "scorecard": rows,
        "scorecard_by_size": scorecard_by_size(con, last),
        "calibration_first_acted": {f"{a} {s}": (d - first).days for a, s, d in acted},
        "capabilities_last_day": [
            {"analysis": c.analysis.title, "supported": c.supported, "unmet": list(c.unmet)}
            for c in engine.capabilities(con, as_of=last)
        ],
        "delay_points": delay_points(con),
        "totals_check": totals_check(con, total),
        "data": {
            "rows_total_cut": len(total),
            "rows_channel_cut": len(channel),
            "purchases": float(total["conversions"].sum()),
        },
        "totals": day_totals(days),
    }
    con.close()
    write_result(result, args.out)
    return result


def delay_points(con: duckdb.DuckDBPyConnection) -> dict:
    """What the delay forecast says about conversions that are already complete: the ratio
    of its point to what had arrived, by analysis and age."""
    return {
        f"{a} {s}": {"n": n, "point_over_seen_mean": r, "range_width_mean": w}
        for a, s, n, r, w in con.execute("""
            select analysis, stratum, count(*),
                   round(avg(point / nullif(baselines['naive'], 0)), 4),
                   round(avg((hi - lo) / nullif(point, 0)), 4)
            from engine.estimates where analysis like 'delay_forecast%'
            group by 1, 2 order by 1, 2""").fetchall()
    }


def totals_check(con: duckdb.DuckDBPyConnection, total: pd.DataFrame) -> dict:
    """Campaign totals and cost per purchase from the ledger, beside the file's own sums."""
    led = con.execute("""
        select campaign_key, sum(spend) spend, sum(conversions) conv from (
            select campaign_key, date, arg_max(spend, known_at) spend,
                   arg_max(conversions, known_at) conversions
            from engine.observations where breakdown = '' group by 1, 2) group by 1""").df()
    last = con.execute("select max(known_at) from engine.observations").fetchone()[0]
    src = total[total["date"] <= last].groupby("campaign_id")[["spend", "conversions"]].sum()
    j = led.set_index("campaign_key").join(src.add_suffix("_file"))
    return {
        "series": len(j),
        "spend_max_abs_diff": float((j["spend"] - j["spend_file"]).abs().max()),
        "conv_max_abs_diff": float((j["conv"] - j["conversions_file"]).abs().max()),
    }


# ------------------------------------------------------------------------------ changes


def run_changes(args: argparse.Namespace, series: list[str]) -> dict:
    ch = _script("changes")
    total, channel = load_cuts(args.source, series)
    for stale in (args.scratch, args.scratch.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    con = fresh_warehouse(args.scratch)
    started = time.perf_counter()
    ingest(con, uploads(total, channel, args.restate_days))
    print("ingested", round(time.perf_counter() - started), flush=True)
    first, last_click = con.execute(
        "SELECT min(date), max(date) FILTER (WHERE clicks > 0 OR conversions > 0) "
        "FROM engine.observations"
    ).fetchone()
    last_day = con.execute("SELECT max(known_at) FROM engine.observations").fetchone()[0]
    ends = range(13, (last_click - first).days + 1, args.step)
    plan: dict[date, list[engine.ChangeDetection]] = {}
    for e in ends:
        for k in (int(x) for x in args.lags.split(",")):
            as_of = first + timedelta(days=e + k)
            if as_of <= last_day:
                plan.setdefault(as_of, []).extend(
                    engine.ChangeDetection(lag_days=k, noise=n) for n in args.noises.split(",")
                )
    for i, as_of in enumerate(sorted(plan)):
        engine.run(con, as_of=as_of, analyses=tuple(plan[as_of]))
        if i % 25 == 0:
            print(as_of, round(time.perf_counter() - started), flush=True)
    df = ch.answers(con, first)
    df = df[df["end"].isin(list(ends))]
    df.to_parquet(args.out.with_suffix(".parquet"))
    cells = ch.matured_days(con, last_day)
    judged = ch.judge(df, cells, first, last_click) if (df["k"] == 7).any() else None
    extra = channel_checks(df, total, channel, first, last_click) if judged else None
    result = {
        "series": len(series),
        "first": first.isoformat(),
        "last_click": last_click.isoformat(),
        "ends": [ends.start, ends.stop - 1, ends.step],
        "lags": args.lags,
        "restate_days": args.restate_days,
        "judged": judged,
        "conjura_checks": extra,
        "scorecard": [
            {
                "analysis": str(r.analysis),
                "stratum": r.stratum,
                "n": r.n,
                "coverage": r.coverage,
                "coverage_raw": r.coverage_raw,
                "median_ape": r.median_ape_corrected,
                **{f"weighted_ape_{k}": v for k, v in r.weighted_ape.items()},
            }
            for r in engine.track_record(con, as_of=last_day)
        ],
        "scorecard_by_size": scorecard_by_size(con, last_day),
        "naive_floor": naive_floor(con),
        "seconds": round(time.perf_counter() - started),
    }
    con.close()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"judged": judged, "conjura_checks": extra}, indent=1, default=str))
    return result


def naive_floor(con: duckdb.DuckDBPyConnection) -> list[dict]:
    """Where calibration acted on a next-window forecast, how often the corrected low end
    sits on the `naive` baseline (this window's arrivals), and coverage of each range.
    `correct()` floors a count at `naive`, which suits a delay forecast (the same days can
    only gain conversions) but not a forecast of the next window."""
    return [
        dict(zip(("stratum", "calibrated", "lo_on_naive", "width_ratio"), r, strict=True))
        for r in con.execute("""
            select stratum, count(*),
                   count(*) filter (where abs(lo - baselines['naive']) < 1e-9),
                   round(avg((hi - lo) / nullif(raw_hi - raw_lo, 0)), 3)
            from engine.estimates
            where analysis like 'change@%' and t_resolves_on is not null
              and (cal_bias <> 1 or cal_widen <> 1)
            group by 1 order by 1""").fetchall()
    ]


def channel_checks(
    df: pd.DataFrame, total: pd.DataFrame, channel: pd.DataFrame, first: date, last_click: date
) -> dict:
    """The lines changes.py cannot judge on this data, judged on what the file does hold.

    P3 by spend: as P3, with the series' paid spend moving 25%+ instead of its clicks.
    P5b by clicks: purchases have no channel, so the named channel's own purchases cannot
    persist or not. The engine names a channel by its share of clicks (it splits a
    campaign's change by click share when a segment has no conversions); this checks
    whether that channel's own clicks move persists into the next window.
    """
    out = {}
    t = total.assign(day=[(d - first).days for d in total["date"]])
    for noise, d in df[df.k == 7].groupby("noise"):
        z = d["z"].to_numpy()
        flag_dir = np.where(np.abs(z) > 1.6448536269514722, np.where(z > 0, "up", "down"), "steady")
        d = d.assign(dir=np.where(d["call"] == "too_early", "too_early", flag_dir))
        rows = []
        for r in d.itertuples():
            g = t[t.campaign_id == r.entity_key]
            sp = g[(g.day > r.end - 14) & (g.day <= r.end - 7)]["spend"].sum()
            sc = g[(g.day > r.end - 7) & (g.day <= r.end)]["spend"].sum()
            rows.append((sp, sc))
        sp, sc = np.array(rows).T if rows else (np.array([]), np.array([]))
        ratio = (sc + 1) / (sp + 1)
        moved = ((ratio >= 1.25) | (ratio <= 0.8)) & (d["prev"].to_numpy() >= 100) & (sp > 0)
        agree = np.where(ratio >= 1, d["dir"] == "up", d["dir"] == "down")
        out[noise] = {
            "P3_spend_detected": {
                "n": int(moved.sum()),
                "rate": round(float(agree[moved].mean()), 3) if moved.any() else None,
            },
            "P5b_named_channel_clicks_persist": _clicks_persist(d, channel, first, last_click),
        }
    return out


def _clicks_persist(d: pd.DataFrame, channel: pd.DataFrame, first: date, last_click: date) -> dict:
    flagged = d[d["dir"].isin(["up", "down"]) & d["segment"].notna()]
    c = channel.assign(day=[(x - first).days for x in channel["date"]])
    named, raw = [], []
    for r in flagged.itertuples():
        if r.end + 7 > (last_click - first).days:
            continue
        g = c[c.campaign_id == r.entity_key]

        def win(lo: int, hi: int, g=g) -> pd.Series:
            return g[(g.day > lo) & (g.day <= hi)].groupby("x_channel")["clicks"].sum()

        p, cu, nx = win(r.end - 14, r.end - 7), win(r.end - 7, r.end), win(r.end, r.end + 7)
        idx = p.index.union(cu.index).union(nx.index)
        p, cu, nx = (s.reindex(idx).fillna(0.0) for s in (p, cu, nx))
        mid = np.sqrt((p + 0.5) * (cu + 0.5))
        keeps = pd.Series(np.where(cu >= p, nx + 0.5 >= mid, nx + 0.5 <= mid), index=idx)
        if r.segment in keeps.index:
            named.append(bool(keeps[r.segment]))
            raw.append(bool(keeps[(cu - p).abs().idxmax()]))
    return {
        "n": len(named),
        "named": round(float(np.mean(named)), 3) if named else None,
        "raw_largest": round(float(np.mean(raw)), 3) if raw else None,
    }


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["replay", "changes"])
    parser.add_argument("--source", type=Path, default=get_settings().warehouse_path)
    parser.add_argument("--series", type=int, default=0, help="sample this many series; 0 = all")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--restate-days", type=int, default=7)
    parser.add_argument("--days", type=int, default=0, help="replay: stop after this many days")
    parser.add_argument("--step", type=int, default=7, help="changes: days between window ends")
    parser.add_argument("--lags", default="0,1,2,3,4,5,6,7", help="changes: maturities")
    parser.add_argument("--noises", default="day", help="changes: noise models")
    parser.add_argument("--scratch", type=Path, default=ROOT / "data" / "replay_conjura.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "logs" / "an" / "replay_conjura.json")
    add_ranking_and_totals(parser, "comma-separated CampaignTotal `together` options")
    args = parser.parse_args()
    series = pick_series(args.source, args.series, args.seed)
    print(f"{len(series)} series (seed {args.seed})", flush=True)
    return run_replay(args, series) if args.mode == "replay" else run_changes(args, series)


if __name__ == "__main__":
    main()
