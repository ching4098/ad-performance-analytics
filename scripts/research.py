"""Research questions on the public datasets. Prints JSON.

Usage: python scripts/research.py {delay|quit|uplift|groups} [uplift dataset]
  delay   Criteo: does a campaign ranking made after 1 day hold by day 30?
  quit    KuaiRec: when do viewers leave, second by second?
  uplift  Hillstrom, Criteo: uplift targeting against likely-buyer targeting.
  groups  TaobaoAd: do audience groups differ in what they click?
"""

from __future__ import annotations

import json
import sys

import duckdb
import numpy as np

from adperf.config import get_settings


def con() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='2500MB'; set threads=1; set preserve_insertion_order=false")
    return c


def rows(c: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cur = c.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = a.argsort().argsort(), b.argsort().argsort()
    return float(np.corrcoef(ra, rb)[0, 1])


def delay() -> dict:
    """Conversions are tracked for 30 days after each click, so nothing is censored."""
    c = con()
    windows = {"h1": 3600, "d1": 86400, "d3": 3 * 86400, "d7": 7 * 86400, "d14": 14 * 86400}
    sums = ", ".join(
        f"sum((conversion_ts_offset_s-ts_offset_s<={s})::int) as {k}" for k, s in windows.items()
    )
    # Each conversion is counted once, on its last click, and timed from that click.
    df = c.execute(f"""
        with last as (
            select *, row_number() over (partition by conversion_id order by ts_offset_s desc) as rn
            from staging.stg_criteo_attribution where click=1 and conversion=1),
        conv as (select campaign_id, count(*) as final, {sums} from last where rn=1 group by 1),
        clk as (select campaign_id, count(*) as clicks
                from staging.stg_criteo_attribution where click=1 group by 1)
        select * from clk join conv using (campaign_id)""").df()
    out: dict = {"campaigns_all": len(df)}
    big = df[(df.clicks >= 2000) & (df.final >= 100)].reset_index(drop=True)
    out["campaigns_used"] = len(big)
    out["share_of_clicks_covered"] = float(big.clicks.sum() / df.clicks.sum())
    final_cvr = (big.final / big.clicks).to_numpy()
    top = set(np.argsort(-final_cvr)[: max(1, len(big) // 10)])
    res = {}
    for k in windows:
        seen = (big[k] / big.final).to_numpy()
        cvr = (big[k] / big.clicks).to_numpy()
        early_top = set(np.argsort(-cvr)[: len(top)])
        # Pairs of campaigns whose order flips between the early read and the final one.
        i, j = np.triu_indices(len(big), 1)
        flips = np.mean(np.sign(cvr[i] - cvr[j]) * np.sign(final_cvr[i] - final_cvr[j]) < 0)
        res[k] = {
            "share_seen_overall": float(big[k].sum() / big.final.sum()),
            "share_seen_p10": float(np.quantile(seen, 0.1)),
            "share_seen_p50": float(np.quantile(seen, 0.5)),
            "share_seen_p90": float(np.quantile(seen, 0.9)),
            "spearman_vs_final": _spearman(cvr, final_cvr),
            "top_decile_overlap": len(top & early_top) / len(top),
            "pairs_flipped": float(flips),
        }
    out["by_window"] = res
    # Scale the day-1 count by the global completion rate: how wrong is the forecast per campaign?
    g = big.d1.sum() / big.final.sum()
    err = (big.d1 / g - big.final) / big.final
    out["d1_scaled_forecast_error"] = {
        "p10": float(err.quantile(0.1)),
        "p50": float(err.quantile(0.5)),
        "p90": float(err.quantile(0.9)),
        "mean_abs": float(err.abs().mean()),
        "share_off_by_20pct": float((err.abs() > 0.2).mean()),
    }
    return out


def quit_curve() -> dict:
    c = con()
    small = """(select *, case when video_duration_ms<10000 then 'a: 7-10s'
                 when video_duration_ms<15000 then 'b: 10-15s'
                 when video_duration_ms<30000 then 'c: 15-30s' else 'd: 30s+' end as band
               from staging.stg_kuairec_watch
               where matrix like 'interactions_small%' and video_duration_ms>=7000)"""
    out: dict = {}
    # Survival at whole seconds; hazard = share of those still watching at t who leave before t+1.
    surv = ", ".join(f"avg((play_duration_ms>={t * 1000})::int) as s{t}" for t in range(0, 31))
    for r in rows(c, f"select band, count(*) as views, {surv} from {small} group by 1 order by 1"):
        s = [r[f"s{t}"] for t in range(0, 31)]
        hz = [(s[t] - s[t + 1]) / s[t] if s[t] else None for t in range(0, 30)]
        out[r["band"]] = {
            "views": r["views"],
            "still_watching_at_s": {t: round(s[t], 4) for t in (1, 2, 3, 5, 7, 10, 15, 20, 30)},
            "hazard_per_second": [round(h, 4) if h is not None else None for h in hz[:20]],
        }
    # Where in the video do people leave, relative to its end? Videos of 10s or more.
    out["leave_relative_to_end"] = rows(
        c,
        f"""
        select avg((play_duration_ms < video_duration_ms - 1000)::int) as left_early,
               avg((abs(play_duration_ms - video_duration_ms) <= 1000)::int) as left_within_1s_of_end,
               avg((play_duration_ms > video_duration_ms + 1000)::int) as stayed_past_end
        from {small} where video_duration_ms >= 10000""",
    )[0]
    # How much of leaving within 5 seconds is down to the viewer, and how much to the video?
    out["quit_within_5s_variance_share"] = rows(
        c,
        f"""
        with b as (select user_id, video_id, (play_duration_ms<5000)::int as q from {small}),
             g as (select avg(q) as m, var_pop(q) as v, count(*) as tot from b),
             u as (select avg(q) as a, count(*) as n from b group by user_id),
             i as (select avg(q) as a, count(*) as n from b group by video_id)
        select (select sum(u.n*pow(u.a-g.m,2))/any_value(g.tot*g.v) from u, g) as by_viewer,
               (select sum(i.n*pow(i.a-g.m,2))/any_value(g.tot*g.v) from i, g) as by_video,
               (select corr(play_duration_ms, video_duration_ms) from {small}) as corr_play_vs_length
        """,
    )[0]
    out["video_spread_quit_within_5s"] = rows(
        c,
        f"""
        select quantile_cont(a, 0.1) as p10, quantile_cont(a, 0.5) as p50, quantile_cont(a, 0.9) as p90
        from (select avg((play_duration_ms<5000)::int) as a from {small} group by video_id)""",
    )[0]
    # Planning a skip experiment: a viewer's 5-second quit rate varies, so views are not independent.
    u = c.execute(f"""select user_id, count(*) as n, avg((play_duration_ms<5000)::int) as q
                      from {small} group by 1""").df()
    p = float((u.q * u.n).sum() / u.n.sum())
    between_var = float(np.average((u.q - p) ** 2, weights=u.n))
    icc = between_var / (p * (1 - p))
    out["skip_experiment_plan"] = {
        "quit_within_5s": p,
        "between_viewer_sd": between_var**0.5,
        "icc": icc,
    }
    z = 1.96 + 0.8416
    for delta in (0.02, 0.03, 0.05):
        p2 = p - delta
        n_views = z**2 * (p * (1 - p) + p2 * (1 - p2)) / delta**2
        for m in (1, 10, 30):
            deff = 1 + (m - 1) * icc
            out["skip_experiment_plan"][
                f"viewers_per_arm_delta{int(delta * 100)}pt_{m}views_each"
            ] = int(np.ceil(n_views * deff / m))
    return out


def uplift(only: str | None = None) -> dict:
    from sklearn.ensemble import HistGradientBoostingClassifier as Gbm

    from adperf.analysis.uplift_qini import design_matrix, load_uplift_frame, qini_coefficient

    c = con()
    out: dict = {}
    jobs = (
        ("hillstrom", "visit", 200_000, 5),
        ("hillstrom", "conversion", 200_000, 5),
        # Small effects on a 15% control group need far more rows.
        ("criteo", "visit", 2_000_000, 3),
        ("criteo", "conversion", 2_000_000, 3),
    )
    for ds, outcome, limit, n_seeds in jobs:
        if only and ds != only:
            continue
        df, feats = load_uplift_frame(c, ds, outcome, limit=limit)
        X = design_matrix(df, feats)
        y = df[outcome].to_numpy(dtype=int)
        t = df["treatment"].to_numpy(dtype=int)
        runs = []
        for seed in range(n_seeds):
            rng = np.random.default_rng(seed)
            te = rng.random(len(df)) < 0.3
            tr = ~te

            def fit(
                mask: np.ndarray, seed: int = seed, X: np.ndarray = X, y: np.ndarray = y
            ) -> Gbm:
                return Gbm(max_iter=150, learning_rate=0.08, random_state=seed).fit(
                    X[mask], y[mask]
                )

            m1, m0 = fit(tr & (t == 1)), fit(tr & (t == 0))
            scores = {
                "uplift": m1.predict_proba(X[te])[:, 1] - m0.predict_proba(X[te])[:, 1],
                # What most ad platforms optimise: who converts when shown the ad.
                "likely_buyer": m1.predict_proba(X[te])[:, 1],
                "random": rng.random(te.sum()),
            }
            yt, tt = y[te], t[te]
            run = {}
            for name, s in scores.items():
                order = np.argsort(-s)
                r = {"qini": qini_coefficient(yt, tt, s)}
                for k in (0.1, 0.2, 0.3, 0.5):
                    idx = order[: int(len(order) * k)]
                    lift = yt[idx][tt[idx] == 1].mean() - yt[idx][tt[idx] == 0].mean()
                    # Extra conversions per 1,000 people in the population if only this slice is treated.
                    r[f"lift_top{int(k * 100)}"] = float(lift)
                    r[f"extra_per_1000_top{int(k * 100)}"] = float(lift * k * 1000)
                run[name] = r
            run["ate"] = float(yt[tt == 1].mean() - yt[tt == 0].mean())
            runs.append(run)
        agg: dict = {"n": len(df), "ate_mean": float(np.mean([r["ate"] for r in runs]))}
        for name in ("uplift", "likely_buyer", "random"):
            agg[name] = {
                k: {
                    "mean": float(np.mean([r[name][k] for r in runs])),
                    "min": float(np.min([r[name][k] for r in runs])),
                    "max": float(np.max([r[name][k] for r in runs])),
                }
                for k in runs[0][name]
            }
        out[f"{ds}/{outcome}"] = agg
    return out


def groups() -> dict:
    c = con()
    c.execute("""
        create temp table t as
        select clk::int as clk, final_gender_code as gender, age_level as age,
               pvalue_level as tier, cate_id, price::double as price
        from raw.reczoo_taobaoad_x1""")
    out: dict = {}
    c.execute("""create temp table top as
        select cate_id from t group by 1 order by count(*) desc limit 40""")
    out["top40_categories_share_of_impressions"] = rows(
        c, "select avg((cate_id in (select cate_id from top))::int) as s from t"
    )[0]["s"]
    # Per category: women's click rate over men's. A noise-only spread is estimated from standard errors.
    g = c.execute("""
        select cate_id, sum((gender='2')::int) as n_f, sum((gender='1')::int) as n_m,
               avg(clk) filter (where gender='2') as f, avg(clk) filter (where gender='1') as m,
               avg(clk) as ctr, count(*) as n
        from t where cate_id in (select cate_id from top) group by 1""").df()
    g = g[(g.n_f >= 20000) & (g.n_m >= 20000)]
    lr = np.log(g.f / g.m)
    se2 = (1 - g.f) / (g.f * g.n_f) + (1 - g.m) / (g.m * g.n_m)
    out["gender_ratio_by_category"] = {
        "categories": len(g),
        "ratio_min": float(np.exp(lr.min())),
        "ratio_p10": float(np.exp(lr.quantile(0.1))),
        "ratio_p50": float(np.exp(lr.median())),
        "ratio_p90": float(np.exp(lr.quantile(0.9))),
        "ratio_max": float(np.exp(lr.max())),
        "sd_log_ratio": float(lr.std()),
        "sd_expected_from_noise": float(np.sqrt(se2.mean())),
        "share_women_click_more": float((lr > 0).mean()),
        "category_ctr_min_pct": float(g.ctr.min() * 100),
        "category_ctr_max_pct": float(g.ctr.max() * 100),
    }
    # Per category: youngest two age levels against the rest.
    a = c.execute("""
        select cate_id, sum((age in ('1','2'))::int) as n_y, sum((age in ('4','5','6'))::int) as n_o,
               avg(clk) filter (where age in ('1','2')) as y, avg(clk) filter (where age in ('4','5','6')) as o
        from t where cate_id in (select cate_id from top) group by 1""").df()
    a = a[(a.n_y >= 20000) & (a.n_o >= 20000)]
    la = np.log(a.y / a.o)
    se2 = (1 - a.y) / (a.y * a.n_y) + (1 - a.o) / (a.o * a.n_o)
    out["young_vs_older_ratio_by_category"] = {
        "categories": len(a),
        "ratio_min": float(np.exp(la.min())),
        "ratio_p10": float(np.exp(la.quantile(0.1))),
        "ratio_p50": float(np.exp(la.median())),
        "ratio_p90": float(np.exp(la.quantile(0.9))),
        "ratio_max": float(np.exp(la.max())),
        "sd_log_ratio": float(la.std()),
        "sd_expected_from_noise": float(np.sqrt(se2.mean())),
    }
    for col in ("gender", "tier", "age"):
        out[f"price_quintile_x_{col}"] = rows(
            c,
            f"""
            select {col} as grp, q as price_quintile, count(*) as n, round(avg(clk)*100, 3) as ctr_pct
            from (select *, ntile(5) over (order by price) as q from t where {col} is not null)
            group by 1, 2 having count(*) >= 20000 order by 1, 2""",
        )
    return out


if __name__ == "__main__":
    fn = {"delay": delay, "quit": quit_curve, "uplift": uplift, "groups": groups}[sys.argv[1]]
    result = fn(sys.argv[2]) if sys.argv[1] == "uplift" and len(sys.argv) > 2 else fn()
    print(json.dumps(result, indent=1, default=float))
