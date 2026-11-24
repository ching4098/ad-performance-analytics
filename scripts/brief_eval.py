"""Rank a replay's daily recommendations several ways and score each ordering on what happened.

Reads a replay warehouse written by scripts/replay_criteo.py or replay_ga4.py (use a copy:
scoring writes engine.score_memo). Every number comes from that replay's real data: the
recommendations the engine made, and the outcomes its own scoring read the next week.

Pass rule, fixed before running:
  An ordering passes if, over the evaluable days, its top-5 precision (favoured segment's
  next-week rate really above the other's) is at least 5 points above the uncapped list's
  precision with the day-bootstrap 80% interval of the difference above zero, in both
  halves of the days. Among passing orderings, the highest top-5 precision wins; within 2
  points, the higher share of expected effect captured.

Usage: python scripts/brief_eval.py WAREHOUSE --max-day N --out OUT.json [--seed 1] [--rotate]

--rotate approves each day's top 5 so that advice is not shown again (as engine.brief does
with decided advice); without it each day is ranked on its own. The warehouse must hold no
decisions. --max-day is the last as-of day whose next week is in the data (23 for the
37-day Criteo replay, 77 for GA4).
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import duckdb
import numpy as np

from adperf import engine

KS = (1, 3, 5)
ROTATE = False  # --rotate: advice approved once is not shown again, as engine.brief does


def _rate(metric: engine.Metric, x: float) -> float:
    """Events per unit of exposure, as `Pick.gap` counts them."""
    return 1.0 / x if metric is engine.Metric.CPA else x


def collect(con, max_day: int):
    """Each day's picks (every recommendation, as `engine.brief` sees it uncapped), with
    the outcome the engine's own scoring read for its two segments the next week."""
    first_day = con.execute("SELECT min(as_of) FROM engine.estimates").fetchone()[0]
    last = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()[0]
    engine.track_record(con, as_of=last)  # scores every resolved forecast into the memo
    actual = dict(
        con.execute(
            "SELECT estimate_id, any_value(actual) FROM engine.score_memo "
            "WHERE actual IS NOT NULL GROUP BY 1"
        ).fetchall()
    )
    days = {}
    for d in range(max_day + 1):
        day = first_day + timedelta(days=d)
        rows = []
        for p in engine.brief(con, as_of=day, limit=10**9).items:
            af, ao = actual.get(p.favoured.estimate_id), actual.get(p.other.estimate_id)
            m = p.metric
            judged = af is not None and ao is not None
            real_gap = (_rate(m, af) - _rate(m, ao)) if judged else None
            lo, hi = p.effect_range
            rows.append(
                {
                    "id": p.recommendation.recommendation_id,
                    "campaign": p.favoured.finding.subject.entity.key,
                    "advice": "|".join(
                        (
                            p.favoured.finding.subject.entity.key,
                            p.favoured.finding.subject.segment.key,
                            p.other.finding.subject.segment.key,
                        )
                    ),
                    "effect": p.effect,
                    "lo": lo,
                    "hi": hi,
                    "confidence": p.confidence,
                    "z": p.gap / p.gap_sd if p.gap_sd else 99.0,
                    "volume": p.volume,
                    "resolves": (p.resolves_on - first_day).days,
                    "judged": judged,
                    "right": judged and real_gap > 0,
                    "real_effect": real_gap * p.volume if judged else None,
                }
            )
        days[d] = rows
    return days, {d: len(r) for d, r in days.items()}


def track_record_p(history: list[dict], z: float) -> float:
    """P(right) for a pick at strength z, from earlier resolved picks: the share right among
    the resolved picks in the same z quintile (quintile edges from that history), with a
    uniform prior."""
    if len(history) < 50:
        return 0.5
    zs = np.array([h["z"] for h in history])
    edges = np.quantile(zs, [0.2, 0.4, 0.6, 0.8])
    b = int(np.searchsorted(edges, z))
    same = [h for h, hb in zip(history, np.searchsorted(edges, zs), strict=True) if hb == b]
    return (sum(h["right"] for h in same) + 1) / (len(same) + 2)


def order(rows, how, history, rng):
    if how == "random":
        out = rows[:]
        rng.shuffle(out)
        return out
    if how == "effect":
        key = lambda r: r["effect"]  # noqa: E731
    elif how == "confidence":
        key = lambda r: r["confidence"]  # noqa: E731
    elif how == "effect_x_conf":
        key = lambda r: r["effect"] * r["confidence"]  # noqa: E731
    elif how == "effect_lo":
        key = lambda r: r["lo"]  # noqa: E731
    elif how == "effect_lo_z":  # added after GA4: ranges clear of zero first, the rest by z
        return sorted(rows, key=lambda r: (-max(r["lo"], 0.0), -r["z"], r["id"]))
    elif how == "z":
        key = lambda r: r["z"]  # noqa: E731
    elif how == "track":
        key = lambda r: track_record_p(history, r["z"])  # noqa: E731
    elif how == "track_x_effect":
        key = lambda r: track_record_p(history, r["z"]) * r["effect"]  # noqa: E731
    return sorted(rows, key=lambda r: (-key(r), r["id"]))


def evaluate(days, hows, seed, eval_days):
    rng = random.Random(seed)
    per = {h: defaultdict(list) for h in [*hows, "uncapped"]}  # how -> metric -> per-day values
    decided = defaultdict(set)  # (how, rep) -> advice already shown and approved
    for d in eval_days:
        rows = days[d]
        history = [
            r for dd in days if dd < d for r in days[dd] if r["judged"] and r["resolves"] <= d
        ]
        judged = [r for r in rows if r["judged"]]
        if not judged:
            continue
        total_effect = sum(r["effect"] for r in judged)
        total_real = sum(r["real_effect"] for r in judged)
        for how in hows:
            reps = 200 if how == "random" else 1
            for rep in range(reps):
                pool = [r for r in judged if r["advice"] not in decided[how, rep]]
                ranked = order(pool, how, history, rng)
                if ROTATE:
                    decided[how, rep] |= {r["advice"] for r in ranked[:5]}
                for k in KS:
                    top = ranked[:k]
                    per[how][f"right@{k}"].append(sum(r["right"] for r in top))
                    per[how][f"n@{k}"].append(len(top))
                top5 = ranked[:5]
                per[how]["effect_share@5"].append(sum(r["effect"] for r in top5) / total_effect)
                per[how]["real_share@5"].append(
                    sum(r["real_effect"] for r in top5) / total_real if total_real else np.nan
                )
                per[how]["day"].append(d)
                per[how]["advice"].append([r["advice"] for r in top5])
                per[how]["cells"] += [(r["campaign"], r["right"]) for r in top5]
        per["uncapped"]["right"].append(sum(r["right"] for r in judged))
        per["uncapped"]["n"].append(len(judged))
        per["uncapped"]["day"].append(d)
        per["uncapped"]["cells"] += [(r["campaign"], r["right"]) for r in judged]
    return per


def _tally(cells, camps):
    """(right, judged) per campaign, in the order of `camps`."""
    ix = {c: i for i, c in enumerate(camps)}
    right, n = np.zeros(len(camps)), np.zeros(len(camps))
    for c, ok in cells:
        right[ix[c]] += ok
        n[ix[c]] += 1
    return right, n


def summarise(per, hows, boot_seed):
    out = {}
    unc = per["uncapped"]
    out["uncapped"] = {
        "precision": sum(unc["right"]) / sum(unc["n"]),
        "judged": sum(unc["n"]),
        "days": len(unc["day"]),
    }
    rng = np.random.default_rng(boot_seed)
    udays = unc["day"]
    for how in hows:
        p = per[how]
        res = {}
        for k in KS:
            res[f"p@{k}"] = sum(p[f"right@{k}"]) / sum(p[f"n@{k}"])
        res["effect_share@5"] = float(np.mean(p["effect_share@5"]))
        res["real_share@5"] = float(np.nanmean(p["real_share@5"]))
        res["distinct_advice@5"] = len({a for day in p["advice"] for a in day})
        res["distinct_campaigns@5"] = len({a.split("|")[0] for day in p["advice"] for a in day})
        if how != "random":
            # day bootstrap of (top-5 precision - uncapped precision)
            r5 = np.array(p["right@5"], float)
            n5 = np.array(p["n@5"], float)
            ru, nu = np.array(unc["right"], float), np.array(unc["n"], float)
            assert p["day"] == udays
            diffs = []
            for _ in range(2000):
                i = rng.integers(0, len(udays), len(udays))
                diffs.append(r5[i].sum() / n5[i].sum() - ru[i].sum() / nu[i].sum())
            res["diff@5_80"] = [float(np.quantile(diffs, 0.1)), float(np.quantile(diffs, 0.9))]
            # campaign-clustered bootstrap: the same campaigns recur day after day
            camps = sorted({c for c, _ in unc["cells"]})
            t_r, t_n = _tally(p["cells"], camps)
            u_r, u_n = _tally(unc["cells"], camps)
            diffs = []
            for _ in range(2000):
                w = np.bincount(rng.integers(0, len(camps), len(camps)), minlength=len(camps))
                if (w * t_n).sum() == 0:
                    continue
                diffs.append((w * t_r).sum() / (w * t_n).sum() - (w * u_r).sum() / (w * u_n).sum())
            res["diff@5_80_campaigns"] = [
                float(np.quantile(diffs, 0.1)),
                float(np.quantile(diffs, 0.9)),
            ]
        out[how] = res
    return out


def follow_up(days, eval_days, how="effect_x_conf"):
    """Approve every top-5 pick of each day; compare the predicted effect with what happened."""
    rng = random.Random(0)
    approved, decided = [], set()
    for d in eval_days:
        history = [
            r for dd in days if dd < d for r in days[dd] if r["judged"] and r["resolves"] <= d
        ]
        pool = [r for r in days[d] if r["judged"] and r["advice"] not in decided]
        top = order(pool, how, history, rng)[:5]
        if ROTATE:
            decided |= {r["advice"] for r in top}
        approved += top
    if not approved:
        return {}
    pred = np.array([r["effect"] for r in approved])
    real = np.array([r["real_effect"] for r in approved])
    inside = [r["lo"] <= r["real_effect"] <= r["hi"] for r in approved]
    return {
        "approved": len(approved),
        "sign_right": float(np.mean(real > 0)),
        "range_coverage": float(np.mean(inside)),
        "below_range": float(np.mean([r["real_effect"] < r["lo"] for r in approved])),
        "sum_predicted": float(pred.sum()),
        "sum_realised": float(real.sum()),
        "realised_over_predicted": float(real.sum() / pred.sum()),
        "median_ratio": float(np.median(real / pred)),
        "median_abs_error_share": float(np.median(np.abs(real - pred) / np.abs(pred))),
        "distinct_campaigns": len({r["campaign"] for r in approved}),
    }


def shipped_key(r):
    """engine.Pick.rank_key, on a row: ranges clear of zero by their low end, then by z."""
    return (-max(r["lo"], 0.0), -r["z"], r["id"])


def cap_curve(days, eval_days):
    """Precision and effect share of the shipped top k, each day on its own and approving
    all k each day."""
    judged = {d: [r for r in days[d] if r["judged"]] for d in eval_days}
    out = {}
    for k in (1, 3, 5, 10, 20, 50, 100):
        right = n = 0
        share, advice = [], set()
        for rows in judged.values():
            top = sorted(rows, key=shipped_key)[:k]
            right += sum(r["right"] for r in top)
            n += len(top)
            share.append(sum(r["effect"] for r in top) / sum(r["effect"] for r in rows))
            advice |= {r["advice"] for r in top}
        decided, r2, n2, pred, real = set(), 0, 0, 0.0, 0.0
        for rows in judged.values():
            top = sorted([r for r in rows if r["advice"] not in decided], key=shipped_key)[:k]
            decided |= {r["advice"] for r in top}
            r2 += sum(r["right"] for r in top)
            n2 += len(top)
            pred += sum(r["effect"] for r in top)
            real += sum(r["real_effect"] for r in top)
        out[k] = {
            "each_day_precision": right / n,
            "each_day_effect_share": float(np.mean(share)),
            "each_day_distinct_advice": len(advice),
            "approving_precision": r2 / n2,
            "approving_n": n2,
            "approving_realised_over_predicted": real / pred,
        }
    return out


def confidence_calibration(days, eval_days):
    """Stated chance of holding (Pick.confidence) against the share that held."""
    rows = [r for d in eval_days for r in days[d] if r["judged"]]
    out = []
    for lo, hi in [
        (0, 0.6),
        (0.6, 0.7),
        (0.7, 0.8),
        (0.8, 0.9),
        (0.9, 0.95),
        (0.95, 0.99),
        (0.99, 1.01),
    ]:
        b = [r for r in rows if lo <= r["confidence"] < hi]
        if b:
            out.append(
                {
                    "bin": [lo, hi],
                    "n": len(b),
                    "stated": float(np.mean([r["confidence"] for r in b])),
                    "held": float(np.mean([r["right"] for r in b])),
                }
            )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("warehouse", type=Path)
    ap.add_argument("--max-day", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--rotate", action="store_true")
    args = ap.parse_args()
    global ROTATE
    ROTATE = args.rotate
    con = duckdb.connect(str(args.warehouse))
    days, total_recs = collect(con, args.max_day)
    con.close()
    hows = [
        "random",
        "effect",
        "z",
        "effect_x_conf",
        "effect_lo",
        "effect_lo_z",
        "track",
        "track_x_effect",
    ]
    judged_days = [d for d in sorted(days) if any(r["judged"] for r in days[d])]
    half = len(judged_days) // 2
    splits = {
        "all": judged_days,
        "first_half": judged_days[:half],
        "second_half": judged_days[half:],
    }
    # the track record exists only once picks have resolved: compare everything there too
    tracked = [
        d
        for d in judged_days
        if sum(r["judged"] and r["resolves"] <= d for dd in days if dd < d for r in days[dd]) >= 50
    ]
    if tracked:
        splits["track_days"] = tracked
    result = {
        "recs_per_day": total_recs,
        "picks_per_day": {d: len(r) for d, r in days.items()},
        "judged_per_day": {d: sum(x["judged"] for x in r) for d, r in days.items()},
        "splits": {},
        "follow_up": {},
    }
    for name, ds in splits.items():
        result["splits"][name] = {
            "days": [ds[0], ds[-1], len(ds)],
            **summarise(evaluate(days, hows, args.seed, ds), hows, args.seed),
        }
        for how in ("effect_x_conf", "effect", "z", "effect_lo", "effect_lo_z"):
            result["follow_up"].setdefault(name, {})[how] = follow_up(days, ds, how)
    # everything the engine recommended, top-5 or not, for the follow-up baseline
    allj = [r for d in judged_days for r in days[d] if r["judged"]]
    result["share_lo_above_zero"] = float(np.mean([r["lo"] > 0 for r in allj]))
    result["follow_up_all_picks"] = {
        "n": len(allj),
        "sum_predicted": float(sum(r["effect"] for r in allj)),
        "sum_realised": float(sum(r["real_effect"] for r in allj)),
        "range_coverage": float(np.mean([r["lo"] <= r["real_effect"] <= r["hi"] for r in allj])),
        "sign_right": float(np.mean([r["real_effect"] > 0 for r in allj])),
    }
    # does the same campaign come back day after day?
    seen, repeats = set(), []
    for d in judged_days:
        top = order(days[d], "effect_x_conf", [], random.Random(0))[:5]
        repeats.append(sum(r["campaign"] in seen for r in top))
        seen |= {r["campaign"] for r in top}
    result["top5_campaign_already_shown"] = statistics.mean(repeats) if repeats else None
    result["cap_curve"] = cap_curve(days, judged_days)
    result["confidence_calibration"] = confidence_calibration(days, judged_days)
    args.out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    for name, s in result["splits"].items():
        print(
            f"== {name} days {s['days']}  uncapped {s['uncapped']['precision']:.3f} "
            f"of {s['uncapped']['judged']}"
        )
        for how in hows:
            r = s[how]
            print(
                f"  {how:<15} p@1 {r['p@1']:.3f} p@3 {r['p@3']:.3f} p@5 {r['p@5']:.3f} "
                f"eff@5 {r['effect_share@5']:.3f} real@5 {r['real_share@5']:.3f} "
                f"diff80 {r.get('diff@5_80')} adv {r['distinct_advice@5']} "
                f"camp {r['distinct_campaigns@5']} clus {r.get('diff@5_80_campaigns')}"
            )
    print(json.dumps(result["follow_up"], indent=1))
    print(json.dumps(result["follow_up_all_picks"]))
    print("top5 campaigns already shown on an earlier day:", result["top5_campaign_already_shown"])
    for k, c in result["cap_curve"].items():
        print(
            f"cap {k:>3}: each day {c['each_day_precision']:.3f} share "
            f"{c['each_day_effect_share']:.3f} distinct {c['each_day_distinct_advice']}; "
            f"approving {c['approving_precision']:.3f} of {c['approving_n']}, realised/predicted "
            f"{c['approving_realised_over_predicted']:.3f}"
        )
    for c in result["confidence_calibration"]:
        print(f"confidence {c['bin']}: n={c['n']} stated {c['stated']:.3f} held {c['held']:.3f}")


if __name__ == "__main__":
    main()
