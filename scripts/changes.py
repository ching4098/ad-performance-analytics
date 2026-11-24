"""Judge change detection on the real Criteo and GA4 replays. Nothing is injected or altered.

The pass rule is in docs/findings/2026-11-change-detection.md, fixed before the first run.
Each day's export is ingested as the replay scripts make it; then, for every window end e and
every maturity k = 0..7 days after it, `ChangeDetection(lag_days=k)` runs as of e + k with each
noise model. The k = 7 answers are the matured truth. Ground truth:

  persistence   the matured next window lies on the new side of the geometric midpoint
  traffic       clicks (no delay, little noise) moved by 25% or more
  placebo       the same 14 matured days split into alternate days, so each half holds
                every weekday once; real values, regrouped, so any difference is noise
  maturity      a call made at k < 7 against the call made at k = 7

Usage: python scripts/changes.py criteo|ga4|ga360 [--step 1] [--scratch PATH] [--out PATH]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import time
from datetime import date, timedelta
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

from adperf import engine
from adperf.config import get_settings
from adperf.warehouse import connect

ROOT = Path(__file__).resolve().parents[1]
HORIZON = 7
NOISES = ("week", "day")
Z_FLAG = NormalDist().inv_cdf(0.95)


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def exports(dataset: str, derived: Path, source: Path):
    """(first day, last click day, [(known_at, [(frame, breakdown, name)])])."""
    if dataset == "criteo":
        rc = _script("replay_criteo")
        out = [
            (
                rc.EPOCH + timedelta(days=d),
                [(t, engine.TOTAL, "total"), (s, rc.BREAKDOWN, "x_cat6")],
            )
            for d, (t, s) in enumerate(rc.daily_exports(derived, 30 + HORIZON, HORIZON))
        ]
        return rc.EPOCH, rc.EPOCH + timedelta(days=30), out
    rg = _script("replay_ga4")
    if dataset == "ga360":
        first, users, buys = _script("replay_ga360").load_sessions(source)
        users = users.drop(columns="returning")
    else:
        first, users, buys = rg.load_events(source)
    last = max(users.cohort)
    days = (last - first).days + HORIZON
    out = [
        (first + timedelta(days=d), [(t, engine.TOTAL, "total"), (s, rg.BREAKDOWN, "device")])
        for d, (t, s) in enumerate(rg.daily_exports(first, days, users, buys, HORIZON))
    ]
    return first, last, out


def matured_days(con, last: date) -> pd.DataFrame:
    """Every (campaign, segment, date) cell at age 7, in both cuts: what each day settled at."""
    return (
        con.execute(f"""
        SELECT campaign_key AS entity_key, breakdown, segment, date, conversions, clicks
        FROM engine.observations
        WHERE known_at - date = {HORIZON} AND date <= DATE '{last}'
    """)
        .df()
        .assign(date=lambda d: pd.to_datetime(d["date"]))
    )


def answers(con, first: date) -> pd.DataFrame:
    """Every logged change answer (not its forecast), read back from the ledger."""
    rows = []
    for analysis, key, evidence in con.execute(
        "SELECT analysis, entity_key, evidence FROM engine.estimates "
        "WHERE analysis LIKE 'change@%' AND t_resolves_on IS NULL"
    ).fetchall():
        params = dict(p.split("=") for p in analysis.split("[")[1].rstrip("]").split(","))
        v = {s["code"]: s["values"] for s in json.loads(evidence)["steps"]}
        t, n, c = v["change.total"], v["change.noise"], v["change.call"]
        seg = v.get("change.segment", {})
        rows.append(
            {
                "noise": params["noise"],
                "k": int(params.get("lag", 0)),
                "end": (date.fromisoformat(str(t["cur_to"])) - first).days,
                "entity_key": key,
                "prev": float(t["prev"]),
                "cur": float(t["cur"]),
                "seen": float(t["seen"]),
                "lo": float(t["lo"]),
                "hi": float(t["hi"]),
                "clicks_prev": float(t["clicks_prev"]),
                "clicks_cur": float(t["clicks_cur"]),
                "z": float(n["z"]),
                "rel": float(n["rel"]),
                "model": n["model"],
                "call": c["call"],
                "segment": seg.get("key"),
            }
        )
    return pd.DataFrame(rows)


def z_of(prev, cur, rel):
    m = (prev + cur) / 2
    return np.log((cur + 0.5) / (prev + 0.5)) / np.sqrt(2 / (m + 0.5) + rel)


def call_of(z):
    return np.where(np.abs(z) > Z_FLAG, np.where(z > 0, "up", "down"), "steady")


def judge(df: pd.DataFrame, cells: pd.DataFrame, first: date, last_click: date) -> dict:
    """The pass lines and the reported breakdowns, per noise model."""
    tot = cells[cells.breakdown == ""].pivot_table(
        index="entity_key", columns="date", values="conversions", aggfunc="sum"
    )
    tot = tot.reindex(columns=pd.date_range(tot.columns.min(), tot.columns.max())).fillna(0.0)
    out = {}
    for noise, d in df.groupby("noise"):
        d = d.copy()
        d["dir"] = call_of(d["z"])
        d.loc[d["call"] == "too_early", "dir"] = "too_early"
        mat = d[d.k == 7].set_index(["end", "entity_key"])
        # The next window, matured: the answer for the window ending 7 days later.
        nxt = mat["cur"].rename("next")
        mat = mat.join(
            nxt.set_axis(
                pd.MultiIndex.from_arrays(
                    [nxt.index.get_level_values(0) - 7, nxt.index.get_level_values(1)]
                )
            ),
            how="left",
        )
        size = np.maximum(mat["prev"], mat["cur"])
        mid = np.sqrt((mat["prev"] + 0.5) * (mat["cur"] + 0.5))
        mat["persists"] = np.where(
            mat["cur"] >= mat["prev"], mat["next"] + 0.5 >= mid, mat["next"] + 0.5 <= mid
        )
        has_next = mat["next"].notna() & (
            mat.index.get_level_values(0) + 7 <= (last_click - first).days
        )
        flag = mat["dir"].isin(["up", "down"])

        # P1 placebo: alternate days of the same 14 matured days, with the run's own rel.
        rows = []
        for (end, key), r in mat.iterrows():
            if key not in tot.index:
                continue
            days = pd.date_range(pd.Timestamp(first) + pd.Timedelta(days=end - 13), periods=14)
            if days[-1] > tot.columns.max() or days[0] < tot.columns.min():
                continue
            x = tot.loc[key, days].to_numpy()
            rows.append(
                (
                    end,
                    key,
                    x[0::2].sum(),
                    x[1::2].sum(),
                    r["rel"],
                    x[:7].sum(),
                    x[7:].sum(),
                    r["prev"],
                    r["cur"],
                    r["z"],
                )
            )
        pl = pd.DataFrame(
            rows, columns=["end", "key", "a", "b", "rel", "p_sql", "c_sql", "prev", "cur", "z"]
        )
        pl["z_placebo"] = z_of(pl["a"], pl["b"], pl["rel"])
        big = (pl["a"] + pl["b"]) >= 30
        check = np.abs(z_of(pl["p_sql"], pl["c_sql"], pl["rel"]) - pl["z"]).max()

        # P3 traffic-confirmed shifts.
        cr = (mat["clicks_cur"] + 1) / (mat["clicks_prev"] + 1)
        traffic = (cr >= 1.25) | (cr <= 0.8)
        agree = np.where(cr >= 1, mat["dir"] == "up", mat["dir"] == "down")
        band = pd.cut(
            mat["prev"],
            [10, 30, 100, 300, np.inf],
            right=False,
            labels=["10-29", "30-99", "100-299", "300+"],
        )

        def rate(mask, agree=agree) -> dict:
            return {
                "n": int(mask.sum()),
                "rate": round(float(agree[mask].mean()), 3) if mask.sum() else None,
            }

        p3 = traffic & (mat["prev"] >= 100)
        conv_ratio = ((mat["cur"] + 0.5) / (mat["prev"] + 0.5))[p3]

        # P4 maturity: early calls against the matured call.
        early = d[d.k < 7].join(
            mat[["dir"]].rename(columns={"dir": "truth"}), on=["end", "entity_key"], how="inner"
        )
        early["raw_dir"] = call_of(z_of(early["prev"], early["seen"], early["rel"]))
        sized = np.maximum(early["prev"], early["cur"]) >= 10
        made = early[(early["dir"] != "too_early") & sized]
        by_k = {}
        for k, g in early[sized].groupby("k"):
            m = g[g["dir"] != "too_early"]
            by_k[int(k)] = {
                "n": len(g),
                "too_early": round(float((g["dir"] == "too_early").mean()), 3),
                "agree": round(float((m["dir"] == m["truth"]).mean()), 3) if len(m) else None,
                "seen_so_far_agree": round(float((g["raw_dir"] == g["truth"]).mean()), 3),
                "seen_so_far_false_drops": int(
                    ((g["raw_dir"] == "down") & (g["truth"] != "down")).sum()
                ),
            }
        # P3 by maturity: traffic-confirmed, judged on the early call.
        early_t = early.join(
            pd.DataFrame({"tr": traffic & (mat["prev"] >= 100), "up": cr >= 1}),
            on=["end", "entity_key"],
        )
        p3_by_k = {
            int(k): round(float(np.where(g["up"], g["dir"] == "up", g["dir"] == "down").mean()), 3)
            for k, g in early_t[early_t["tr"].fillna(False).astype(bool)].groupby("k")
        }

        # P5 attribution, on flagged shifts that name a segment.
        seg = cells[cells.breakdown != ""]
        segw = {}
        for (end, key), r in mat[flag & mat["segment"].notna()].iterrows():
            segw[(end, key)] = r["segment"]
        early_seg = early[(early["dir"].isin(["up", "down"])) & early["segment"].notna()]
        same = [
            early_seg_row.segment == segw.get((early_seg_row.end, early_seg_row.entity_key))
            for early_seg_row in early_seg.itertuples()
            if (early_seg_row.end, early_seg_row.entity_key) in segw
        ]
        persist_named, persist_raw = [], []
        sw = seg.pivot_table(
            index=["entity_key", "segment"], columns="date", values="conversions", aggfunc="sum"
        ).fillna(0.0)
        for (end, key), named in segw.items():
            if not has_next.get((end, key), False) or key not in sw.index.get_level_values(0):
                continue
            s = sw.loc[key]
            e_ts = pd.Timestamp(first) + pd.Timedelta(days=end)

            def win(lo, hi, s=s):
                cols = [c for c in s.columns if lo <= c <= hi]
                return s[cols].sum(axis=1)

            p = win(e_ts - pd.Timedelta(days=13), e_ts - pd.Timedelta(days=7))
            c = win(e_ts - pd.Timedelta(days=6), e_ts)
            n = win(e_ts + pd.Timedelta(days=1), e_ts + pd.Timedelta(days=7))
            mid_s = np.sqrt((p + 0.5) * (c + 0.5))
            keeps = np.where(c >= p, n + 0.5 >= mid_s, n + 0.5 <= mid_s)
            keeps = pd.Series(keeps, index=s.index)
            raw = (c - p).abs().idxmax()
            if named in keeps.index:
                persist_named.append(bool(keeps[named]))
                persist_raw.append(bool(keeps[raw]))

        # Account total to campaign: the campaign named as moving the total most, beyond
        # noise, against the campaign with the largest raw move in the total's direction.
        acct = []
        for _, g in mat[has_next].groupby(level=0):
            delta = g["cur"] - g["prev"]
            sign = 1.0 if delta.sum() >= 0 else -1.0
            m = (g["prev"] + g["cur"]) / 2
            v = g["prev"] + g["cur"] + g["rel"] * m**2
            part = delta * np.clip(1 - v / np.maximum(delta**2, 1e-12), 0, 1) * sign
            if part.max() > 0:
                acct.append(
                    (
                        bool(g["persists"][part.idxmax()]),
                        bool(g["persists"][(delta * sign).idxmax()]),
                    )
                )

        persisted = flag & has_next & (size >= 10)
        # The truth's own ceiling, whatever the detector: how often large matured moves
        # (over 50%, 100+ conversions) persist.
        large = (
            has_next
            & (size >= 100)
            & (np.abs(np.log((mat["cur"] + 0.5) / (mat["prev"] + 0.5))) > np.log(1.5))
        )
        out[noise] = {
            "comparisons_matured": len(mat),
            "model_used": mat["model"].value_counts().to_dict(),
            "flag_rate_real": round(float(flag[size >= 10].mean()), 3),
            "P1_placebo_flag_rate": round(float((np.abs(pl["z_placebo"][big]) > Z_FLAG).mean()), 3)
            if big.any()
            else None,
            "P1_n": int(big.sum()),
            "z_check_max_abs_diff": float(check) if len(pl) else None,
            "P2_flags_that_persist": round(float(mat["persists"][persisted].mean()), 3)
            if persisted.any()
            else None,
            "P2_n": int(persisted.sum()),
            "P2_ceiling_large_moves_persist": round(float(mat["persists"][large].mean()), 3)
            if large.any()
            else None,
            "P2_ceiling_n": int(large.sum()),
            "P2_by_band": {
                str(b): round(float(mat["persists"][persisted & (band == b)].mean()), 3)
                if (persisted & (band == b)).any()
                else None
                for b in band.cat.categories
            },
            "P2_unflagged_persist": round(
                float(mat["persists"][~flag & has_next & (size >= 10)].mean()), 3
            ),
            "P3_traffic_detected": rate(p3),
            "P3_conv_ratio_median": round(float(np.exp(np.log(conv_ratio).abs().median())), 3)
            if len(conv_ratio)
            else None,
            "P3_by_band": {str(b): rate(traffic & (band == b)) for b in band.cat.categories},
            "P3_by_size": {
                "25-50%": rate(p3 & (((cr >= 1.25) & (cr < 1.5)) | ((cr <= 0.8) & (cr > 1 / 1.5)))),
                "50%+": rate(p3 & ((cr >= 1.5) | (cr <= 1 / 1.5))),
            },
            "P3_by_maturity": p3_by_k,
            "P4_early_agree": round(float((made["dir"] == made["truth"]).mean()), 3)
            if len(made)
            else None,
            "P4_n": len(made),
            "P4_by_k": by_k,
            "P5a_same_segment_early": round(float(np.mean(same)), 3) if same else None,
            "P5a_n": len(same),
            "P5b_named_persists": round(float(np.mean(persist_named)), 3)
            if persist_named
            else None,
            "P5b_raw_largest_persists": round(float(np.mean(persist_raw)), 3)
            if persist_raw
            else None,
            "P5b_n": len(persist_named),
            "P5c_total_named_campaign_persists": round(float(np.mean([a for a, _ in acct])), 3)
            if acct
            else None,
            "P5c_total_raw_largest_persists": round(float(np.mean([b for _, b in acct])), 3)
            if acct
            else None,
            "P5c_n": len(acct),
        }
    return out


def main() -> dict:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=["criteo", "ga4", "ga360"])
    parser.add_argument("--step", type=int, default=1, help="days between window ends")
    parser.add_argument("--derived", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument("--source", type=Path, default=get_settings().warehouse_path)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lags", default="0,1,2,3,4,5,6,7", help="maturities to run")
    parser.add_argument("--noises", default=",".join(NOISES))
    parser.add_argument(
        "--judge-only",
        action="store_true",
        help="judge the answers already logged in --scratch; run nothing",
    )
    args = parser.parse_args()

    if not args.judge_only:
        _, _, days = exports(args.dataset, args.derived, args.source)
        for stale in (args.scratch, args.scratch.with_suffix(".duckdb.wal")):
            stale.unlink(missing_ok=True)
    con = connect(args.scratch)
    started = time.perf_counter()
    if not args.judge_only:
        for known, parts in days:
            for frame, bd, name in parts:
                engine.ingest_rows(
                    con,
                    frame,
                    platform=args.dataset,
                    breakdown=bd,
                    known_at=known,
                    source_file=f"{args.dataset}_{known}_{name}",
                )
    first, last_click = con.execute(
        "SELECT min(date), max(date) FILTER (WHERE clicks > 0) FROM engine.observations"
    ).fetchone()
    ends = range(13, (last_click - first).days + 1, args.step)
    if not args.judge_only:
        plan: dict[date, list[engine.ChangeDetection]] = {}
        for e in ends:
            for k in (int(x) for x in args.lags.split(",")):
                as_of = first + timedelta(days=e + k)
                if as_of <= days[-1][0]:
                    plan.setdefault(as_of, []).extend(
                        engine.ChangeDetection(lag_days=k, noise=n) for n in args.noises.split(",")
                    )
        for as_of in sorted(plan):
            engine.run(con, as_of=as_of, analyses=tuple(plan[as_of]))
            print(as_of, round(time.perf_counter() - started), flush=True)
    last_day = con.execute("SELECT max(known_at) FROM engine.observations").fetchone()[0]
    df = answers(con, first)
    df = df[df["end"].isin(list(ends))]
    df.to_parquet(args.out.with_suffix(".parquet"))
    cells = matured_days(con, last_day)
    scorecard = [
        {
            "analysis": str(r.analysis),
            "stratum": r.stratum,
            "n": r.n,
            "coverage": r.coverage,
            "coverage_raw": r.coverage_raw,
            "median_ape": r.median_ape_corrected,
            **{f"median_ape_{k}": v for k, v in r.median_ape_baselines.items()},
            **{f"weighted_ape_{k}": v for k, v in r.weighted_ape.items()},
        }
        for r in engine.track_record(con, as_of=last_day)
    ]
    result = {
        "dataset": args.dataset,
        "first": first.isoformat(),
        "ends": [ends.start, ends.stop - 1, ends.step],
        "judged": judge(df, cells, first, last_click) if (df["k"] == 7).any() else None,
        "scorecard": scorecard,
        "seconds": round(time.perf_counter() - started),
    }
    con.close()
    args.out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result["judged"], indent=1, default=str))
    return result


if __name__ == "__main__":
    main()
