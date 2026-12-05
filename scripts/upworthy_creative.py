from __future__ import annotations

import argparse
import json
import math
from itertools import combinations
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf.config import get_settings

USAGE = """Creative differences inside the Upworthy randomised headline tests.

Reads staging.stg_upworthy_packages (run `adperf fetch upworthy`, `adperf load upworthy`,
`adperf build` first) and keeps only tests without randomization_risk and packages with
impressions. Prints JSON with:

  spread     observed and noise-corrected spread of click rate within tests
  winners    best vs runner-up two-proportion z-tests, Benjamini-Hochberg across tests
  creative   image vs headline effects from package pairs that differ in one field only
  holdout    the winner rule fitted on exploratory, replayed on holdout tests, plus
             creatives (headline + image) that appear in both sets

Examples:
  python scripts/upworthy_creative.py
  python scripts/upworthy_creative.py --db data/upworthy.duckdb --sims 400 --out result.json
"""

FIELDS = ("headline", "image_id", "excerpt", "lede", "share_text", "square")


def load(db: Path, dataset: str) -> pd.DataFrame:
    con = duckdb.connect(str(db), read_only=True)
    try:
        df = con.execute(
            """
            select dataset, test_id, package_index, headline, image_id,
                   coalesce(excerpt, '') as excerpt, coalesce(lede, '') as lede,
                   coalesce(share_text, '') as share_text, coalesce(square, '') as square,
                   impressions, clicks, winner, created_at
            from staging.stg_upworthy_packages
            where dataset = ? and not randomization_risk and impressions > 0
            """,
            [dataset],
        ).df()
    finally:
        con.close()
    g = df.groupby("test_id")
    keep = (g["test_id"].transform("size") >= 2) & (g["clicks"].transform("sum") > 0)
    return df[keep].reset_index(drop=True)


def with_test_rates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    g = out.groupby("test_id")
    out["ctr"] = out["clicks"] / out["impressions"]
    out["test_n"] = g["impressions"].transform("sum")
    out["test_p"] = g["clicks"].transform("sum") / out["test_n"]
    out["k"] = g["test_id"].transform("size")
    out["rel"] = out["ctr"] / out["test_p"]
    return out


def tau_components(df: pd.DataFrame) -> pd.DataFrame:
    d = with_test_rates(df)
    d["a"] = d["impressions"] * (d["ctr"] - d["test_p"]) ** 2
    d["c"] = d["test_p"] ** 2 * d["impressions"] * (1 - d["impressions"] / d["test_n"])
    t = d.groupby("test_id").agg(a=("a", "sum"), c=("c", "sum"), k=("k", "first"))
    p = d.groupby("test_id")["test_p"].first()
    t["b"] = (t["k"] - 1) * p * (1 - p)
    t["chi2"] = t["a"] / (p * (1 - p))
    return t


def tau(t: pd.DataFrame) -> float:
    v = (t["a"] - t["b"]).sum() / t["c"].sum()
    return float(math.sqrt(max(v, 0.0)))


def boot(t: pd.DataFrame, stat, n: int, rng: np.random.Generator) -> list[float]:
    vals = [stat(t.iloc[rng.integers(0, len(t), len(t))]) for _ in range(n)]
    return [round(float(np.quantile(vals, 0.025)), 4), round(float(np.quantile(vals, 0.975)), 4)]


def chi2_sf(x: float, df: int) -> float:
    if x <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 0.5 * math.erfc(z / math.sqrt(2))


def bh(p: np.ndarray, q: float) -> np.ndarray:
    order = np.argsort(p)
    m = len(p)
    passed = p[order] <= q * np.arange(1, m + 1) / m
    cut = np.max(np.nonzero(passed)[0]) + 1 if passed.any() else 0
    out = np.zeros(m, dtype=bool)
    out[order[:cut]] = True
    return out


def spread(df: pd.DataFrame, n_boot: int, rng: np.random.Generator) -> dict:
    d = with_test_rates(df).sort_values(["test_id", "ctr"], ascending=[True, False])
    g = d.groupby("test_id")
    top = g["ctr"].nth(0).to_numpy()
    second = g["ctr"].nth(1).to_numpy()
    worst = g["ctr"].min().to_numpy()
    mean = g["test_p"].first().to_numpy()
    t = tau_components(df)
    p_any = np.array([chi2_sf(x, k - 1) for x, k in zip(t["chi2"], t["k"], strict=True)])
    return {
        "tests": len(t),
        "packages": len(df),
        "median_packages_per_test": float(t["k"].median()),
        "median_impressions_per_package": float(df["impressions"].median()),
        "median_test_ctr": round(float(np.median(mean)), 5),
        "created_at_span_minutes_p50_p90_p99": [
            round(float(v), 1)
            for v in np.quantile(
                g["created_at"].agg(lambda c: (c.max() - c.min()).total_seconds() / 60),
                [0.5, 0.9, 0.99],
            )
        ],
        "observed": {
            "median_best_over_worst_where_worst_clicked": round(
                float(np.median(top[worst > 0] / worst[worst > 0])), 3
            ),
            "share_tests_worst_has_no_clicks": round(float((worst == 0).mean()), 4),
            "median_best_over_runner_up": round(
                float(np.median(top[second > 0] / second[second > 0])), 3
            ),
            "median_best_over_test_mean": round(float(np.median(top / mean)), 3),
            "p90_best_over_test_mean": round(float(np.quantile(top / mean, 0.9)), 3),
        },
        "true_relative_sd": round(tau(t), 4),
        "true_relative_sd_ci95": boot(t, tau, n_boot, rng),
        "share_tests_any_difference_bh05": round(float(bh(p_any, 0.05).mean()), 4),
        "by_design": {
            kind: {
                "tests": len(sub),
                "true_relative_sd": round(tau(sub), 4),
                "true_relative_sd_ci95": boot(sub, tau, n_boot, rng),
            }
            for kind, sub in t.join(design(df)).groupby("design")
        },
    }


def design(df: pd.DataFrame) -> pd.Series:
    g = df.groupby("test_id").agg(h=("headline", "nunique"), i=("image_id", "nunique"))
    kind = np.select(
        [(g["h"] > 1) & (g["i"] > 1), g["h"] > 1, g["i"] > 1],
        ["headline_and_image", "headline_only", "image_only"],
        "neither",
    )
    return pd.Series(kind, index=g.index, name="design")


def top_two(df: pd.DataFrame) -> pd.DataFrame:
    d = with_test_rates(df).sort_values(["test_id", "ctr"], ascending=[True, False])
    g = d.groupby("test_id")
    a, b = g.nth(0).set_index("test_id"), g.nth(1).set_index("test_id")
    pooled = (a["clicks"] + b["clicks"]) / (a["impressions"] + b["impressions"])
    se = np.sqrt(pooled * (1 - pooled) * (1 / a["impressions"] + 1 / b["impressions"]))
    z = (a["ctr"] - b["ctr"]) / se.replace(0, np.nan)
    out = pd.DataFrame(
        {
            "k": a["k"],
            "lift_over_runner_up": a["ctr"] / b["ctr"] - 1,
            "lift_over_test": a["rel"] - 1,
            "z": z.fillna(0.0),
            "best_index": a["package_index"],
            "best_flag_winner": a["winner"],
        }
    )
    out["p"] = [math.erfc(abs(v) / math.sqrt(2)) for v in out["z"]]
    return out


def winners(df: pd.DataFrame, q: float) -> tuple[dict, pd.DataFrame]:
    t = top_two(df)
    t["called"] = bh(t["p"].to_numpy(), q)
    flagged = df.groupby("test_id")["winner"].any()
    called = t[t["called"]]
    return {
        "tests": len(t),
        "share_nominal_p05": round(float((t["p"] < 0.05).mean()), 4),
        "share_called_bh": round(float(t["called"].mean()), 4),
        "called": int(t["called"].sum()),
        "median_lift_over_runner_up_all": round(float(t["lift_over_runner_up"].median()), 4),
        "median_lift_over_runner_up_called": round(float(called["lift_over_runner_up"].median()), 4)
        if len(called)
        else None,
        "median_lift_over_test_called": round(float(called["lift_over_test"].median()), 4)
        if len(called)
        else None,
        "share_tests_with_archive_winner_flag": round(float(flagged.mean()), 4),
        "share_flagged_tests_called_bh": round(
            float(t.loc[flagged[flagged].index.intersection(t.index), "called"].mean()), 4
        ),
        "archive_winner_is_our_top_when_flagged": round(
            float(t.loc[flagged[flagged].index.intersection(t.index), "best_flag_winner"].mean()), 4
        ),
    }, t


def pair_rows(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, g in df.groupby("test_id"):
        recs = g.to_dict("records")
        for x, y in combinations(recs, 2):
            diff = [f for f in FIELDS if x[f] != y[f]]
            if x["clicks"] == 0 or y["clicks"] == 0:
                continue
            kind = diff[0] if len(diff) == 1 else ("identical" if not diff else "several")
            rows.append(
                {
                    "test_id": x["test_id"],
                    "kind": kind,
                    "d": math.log(x["clicks"] / x["impressions"])
                    - math.log(y["clicks"] / y["impressions"]),
                    "v": 1 / x["clicks"]
                    - 1 / x["impressions"]
                    + 1 / y["clicks"]
                    - 1 / y["impressions"],
                }
            )
    return pd.DataFrame(rows)


def effect_sd(p: pd.DataFrame) -> float:
    v = float((p["d"] ** 2).mean() - p["v"].mean())
    return math.sqrt(max(v, 0.0) / 2)


def creative(df: pd.DataFrame, n_boot: int, rng: np.random.Generator) -> dict:
    pairs = pair_rows(df)
    out: dict = {}
    for kind in ("image_id", "headline", "excerpt", "share_text", "lede", "identical"):
        sub = pairs[pairs["kind"] == kind]
        if sub.empty:
            continue
        tests = sub["test_id"].unique()
        grouped = {k: v for k, v in sub.groupby("test_id")}

        def stat(idx: np.ndarray, grouped=grouped, tests=tests) -> float:
            return effect_sd(pd.concat([grouped[tests[i]] for i in idx]))

        draws = [stat(rng.integers(0, len(tests), len(tests))) for _ in range(n_boot)]
        sd = effect_sd(sub)
        out[kind] = {
            "pairs": len(sub),
            "tests": len(tests),
            "observed_median_abs_log_ratio": round(float(sub["d"].abs().median()), 4),
            "noise_median_sd": round(float(np.sqrt(sub["v"]).median()), 4),
            "true_sd_log_ctr_per_version": round(sd, 4),
            "ci95": [
                round(float(np.quantile(draws, 0.025)), 4),
                round(float(np.quantile(draws, 0.975)), 4),
            ],
            "typical_factor": round(math.exp(sd), 4),
        }
    return out


def simulate_rule(
    df: pd.DataFrame,
    sd_log: float,
    prior: str,
    q: float,
    sims: int,
    rng: np.random.Generator,
) -> dict:
    d = with_test_rates(df).sort_values("test_id").reset_index(drop=True)
    n = d["impressions"].to_numpy()
    base = d["test_p"].to_numpy()
    fire, right, true_lift, seen_lift = [], [], [], []
    for _ in range(sims):
        e = (
            rng.normal(0.0, sd_log, len(d))
            if prior == "normal"
            else rng.laplace(0.0, sd_log / math.sqrt(2), len(d))
        )
        p_true = np.clip(base * np.exp(e), 1e-6, 0.5)
        x = rng.binomial(n, p_true)
        sim = d.assign(clicks=x, true_p=p_true)
        t = top_two(sim)
        called = bh(t["p"].to_numpy(), q)
        best_true = sim.loc[sim.groupby("test_id")["true_p"].idxmax(), ["test_id", "package_index"]]
        best_true = best_true.set_index("test_id")["package_index"].reindex(t.index)
        true_rel = (
            sim.set_index(["test_id", "package_index"])["true_p"]
            / sim.groupby("test_id")["true_p"].transform("mean").to_numpy()
        )
        picked = true_rel.reindex(list(zip(t.index, t["best_index"], strict=True))).to_numpy()
        fire.append(called.mean())
        right.append((t["best_index"].to_numpy() == best_true.to_numpy())[called].mean())
        true_lift.append(np.median(picked[called] - 1))
        seen_lift.append(np.median(t["lift_over_test"].to_numpy()[called]))
    return {
        "prior": prior,
        "sd_log": sd_log,
        "sims": sims,
        "predicted_share_called": round(float(np.mean(fire)), 4),
        "predicted_share_called_range": [round(float(min(fire)), 4), round(float(max(fire)), 4)],
        "predicted_called_is_truly_best": round(float(np.mean(right)), 4),
        "predicted_median_observed_lift_over_test_called": round(float(np.mean(seen_lift)), 4),
        "predicted_median_true_lift_over_test_called": round(float(np.mean(true_lift)), 4),
    }


def within_set(df: pd.DataFrame) -> dict:
    d = with_test_rates(df)
    d["log_rel"] = np.log(np.maximum(d["rel"], 1e-6))
    per = d.groupby(["headline", "image_id", "test_id"])["log_rel"].mean().reset_index()
    tests_per = per.groupby(["headline", "image_id"])["test_id"].transform("size")
    median_rel = {
        "median_rel_creatives_in_2plus_tests": round(
            float(np.exp(per.loc[tests_per >= 2, "log_rel"].median())), 4
        ),
        "median_rel_creatives_in_1_test": round(
            float(np.exp(per.loc[tests_per == 1, "log_rel"].median())), 4
        ),
    }
    per = per[per.groupby(["headline", "image_id"])["test_id"].transform("size") >= 2]
    g = per.sort_values("test_id").groupby(["headline", "image_id"])["log_rel"]
    first, rest = g.first(), g.apply(lambda s: s.iloc[1:].mean())
    return {
        "creatives_in_2plus_tests": len(first),
        "spearman_first_test_vs_rest": round(float(first.corr(rest, "spearman")), 4),
        **median_rel,
    }


def repeats(ex: pd.DataFrame, ho: pd.DataFrame, ex_called: pd.DataFrame) -> dict:
    def per_creative(df: pd.DataFrame) -> pd.DataFrame:
        d = with_test_rates(df)
        d["log_rel"] = np.log(np.maximum(d["rel"], 1e-6))
        return d.groupby(["headline", "image_id"]).agg(
            log_rel=("log_rel", "mean"), n=("impressions", "sum")
        )

    e, h = per_creative(ex), per_creative(ho)
    both = e.add_suffix("_ex").join(h.add_suffix("_ho"), how="inner")
    d = with_test_rates(ex)
    win_keys = (
        d.merge(
            ex_called[ex_called["called"]][["best_index"]].reset_index(),
            left_on=["test_id", "package_index"],
            right_on=["test_id", "best_index"],
        )[["headline", "image_id"]]
        .drop_duplicates()
        .set_index(["headline", "image_id"])
        .index
    )
    is_win = both.index.isin(win_keys)
    return {
        "within_exploratory": within_set(ex),
        "within_holdout": within_set(ho),
        "creatives_in_both_sets": len(both),
        "spearman_log_rel": round(
            float(both["log_rel_ex"].corr(both["log_rel_ho"], "spearman")), 4
        ),
        "called_winners_in_both": int(is_win.sum()),
        "called_winners_holdout_median_rel": round(
            float(np.exp(both.loc[is_win, "log_rel_ho"].median())), 4
        ),
        "called_winners_holdout_share_above_test_mean": round(
            float((both.loc[is_win, "log_rel_ho"] > 0).mean()), 4
        ),
        "others_holdout_median_rel": round(
            float(np.exp(both.loc[~is_win, "log_rel_ho"].median())), 4
        ),
        "others_holdout_share_above_test_mean": round(
            float((both.loc[~is_win, "log_rel_ho"] > 0).mean()), 4
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--db", type=Path, default=None, help="warehouse (default: settings)")
    parser.add_argument("--q", type=float, default=0.05, help="Benjamini-Hochberg FDR level")
    parser.add_argument("--boot", type=int, default=200, help="bootstrap draws over tests")
    parser.add_argument("--sims", type=int, default=200, help="simulated replays of the rule")
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--out", type=Path, default=None, help="also write the JSON here")
    args = parser.parse_args()
    db = args.db or get_settings().warehouse
    rng = np.random.default_rng(args.seed)
    ex, ho = load(db, "exploratory"), load(db, "holdout")
    ex_spread = spread(ex, args.boot, rng)
    ex_win, ex_t = winners(ex, args.q)
    ho_win, _ = winners(ho, args.q)
    result = {
        "exploratory": {
            "spread": ex_spread,
            "winners": ex_win,
            "creative": creative(ex, args.boot, rng),
        },
        "holdout": {
            "spread": spread(ho, args.boot, rng),
            "winners": ho_win,
            "creative": creative(ho, args.boot, rng),
            "rule_predicted_from_exploratory": [
                simulate_rule(ho, ex_spread["true_relative_sd"], prior, args.q, args.sims, rng)
                for prior in ("normal", "laplace")
            ],
            "repeated_creatives": repeats(ex, ho, ex_t),
        },
    }
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
