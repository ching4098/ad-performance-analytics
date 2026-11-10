"""Watch time on real video ads (Teads, one day of outstream impressions). Prints JSON.

Usage: python scripts/teads.py {overview|curve|drivers|model}
  overview  watch time by creative length, device, country
  curve     share still watching at each second, by creative length
  drivers   how much of the variance in seconds played each factor explains on its own
  model     gradient-boosted watch-time model: what a creative, a placement and a
            viewer's history add, scored on held-out creatives
"""

from __future__ import annotations

import json
import sys

import duckdb
import numpy as np

from adperf.config import get_settings

T = "staging.stg_teads_watchtime"
LEN_BAND = """case when creative_duration_s <= 15 then '1: <=15s'
                   when creative_duration_s <= 20 then '2: 16-20s'
                   when creative_duration_s <= 30 then '3: 21-30s'
                   when creative_duration_s <= 60 then '4: 31-60s' else '5: 60s+' end"""


def con() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='8GB'")
    return c


def rows(c: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cur = c.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def overview() -> dict:
    c = con()
    stats = """count(*) as n, round(avg(seconds_played), 2) as mean_s,
               median(seconds_played) as median_s,
               round(avg((seconds_played = 0)::int), 4) as zero_s,
               round(avg((seconds_played >= creative_duration_s)::int), 4) as completed"""
    return {
        "overall": rows(c, f"select {stats}, round(avg(watch_ratio), 4) as mean_ratio from {T}")[0],
        "by_length": rows(
            c,
            f"""select {LEN_BAND} as length, {stats},
                                 round(median(watch_ratio), 4) as median_ratio
                                 from {T} group by 1 order by 1""",
        ),
        "by_device": rows(
            c,
            f"select ua_device as device, {stats} from {T} group by 1 "
            "having count(*) > 1000 order by n desc",
        ),
        "by_country": rows(
            c, f"select ua_country as country, {stats} from {T} group by 1 order by n desc limit 12"
        ),
        "seconds_played_above_length": rows(
            c,
            f"""
            select avg((seconds_played > creative_duration_s)::int) as share,
                   max(seconds_played) as max_s from {T}""",
        )[0],
        "first_view_vs_returning": rows(
            c,
            f"""
            select user_avg_seconds_played is null as first_view, {stats}
            from {T} group by 1 order by 1""",
        ),
    }


def curve() -> dict:
    c = con()
    cols = ", ".join(f"avg((seconds_played >= {t})::int) as s{t}" for t in range(0, 31))
    out = {}
    for r in rows(
        c, f"select {LEN_BAND} as band, count(*) as n, {cols} from {T} group by 1 order by 1"
    ):
        s = [r[f"s{t}"] for t in range(0, 31)]
        out[r["band"]] = {
            "n": r["n"],
            "still_watching_at_s": {t: round(s[t], 4) for t in (1, 2, 3, 5, 7, 10, 15, 20, 30)},
            "leave_rate_per_second": [
                round((s[t] - s[t + 1]) / s[t], 4) if s[t] else None for t in range(0, 20)
            ],
        }
    return out


FACTORS = {
    "creative": "creative_id",
    "campaign": "campaign_id",
    "advertiser": "advertiser_id",
    "placement": "placement_id",
    "website": "website_id",
    "country": "ua_country",
    "device": "ua_device",
    "os": "ua_os",
    "browser": "ua_browser",
    "creative_length": "creative_duration_s",
    "viewer_history_decile": "ntile(10) over (order by user_avg_seconds_played)",
}


def drivers() -> dict:
    """One-way eta squared: share of variance in seconds played explained by each factor.

    Factors with many levels overfit, so each is also scored on a split: group means from
    half the data, applied to the other half. Viewer history is scored on returning viewers
    only, since first views have none.
    """
    c = con()
    c.execute(f"""create temp table b as
        select *, hash(auction_id) % 2 = 0 as fit_half from {T}""")
    out: dict = {}
    for name, expr in FACTORS.items():
        where = "where user_avg_seconds_played is not null" if "history" in name else ""
        r = rows(
            c,
            f"""
            with g as (select *, ({expr})::varchar as k from b {where}),
                 m as (select k, avg(seconds_played) as mk, count(*) as nk
                       from g where fit_half group by 1),
                 tot as (select avg(seconds_played) as mu, var_pop(seconds_played) as v,
                                count(*) as n from g),
                 test as (select g.seconds_played as y, coalesce(m.mk, t.mu) as p, t.mu, t.v
                          from g left join m using (k), (select avg(seconds_played) as mu,
                          var_pop(seconds_played) as v from g where fit_half) t
                          where not g.fit_half)
            select
              (select count(distinct k) from g) as levels,
              (select sum(nk * pow(mk - (select mu from tot), 2)) from
                 (select k, avg(seconds_played) as mk, count(*) as nk from g group by 1))
                 / (select n * v from tot) as eta2_in_sample,
              1 - sum(pow(y - p, 2)) / sum(pow(y - mu, 2)) as r2_held_out
            from test""",
        )[0]
        out[name] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
    return out


def model() -> dict:
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.inspection import permutation_importance

    c = con()
    df = c.execute(f"""
        select seconds_played, creative_duration_s, creative_id, campaign_id, advertiser_id,
               placement_id, website_id, ua_country, ua_os, ua_browser, ua_device,
               user_avg_seconds_played, hour(shown_at at time zone 'UTC') as hour_utc
        from {T} using sample reservoir(1500000 rows) repeatable (0)""").df()
    y = df.pop("seconds_played").to_numpy(dtype=float)
    cat = [
        "creative_id",
        "campaign_id",
        "advertiser_id",
        "placement_id",
        "website_id",
        "ua_country",
        "ua_os",
        "ua_browser",
        "ua_device",
    ]
    X = df.copy()
    for col in cat:
        # Keep the 250 commonest levels per column; the rest share one code.
        top = X[col].value_counts().index[:250]
        X[col] = X[col].where(X[col].isin(top)).astype("category").cat.codes
    # Hold out whole creatives, so the score is for ads the model has not seen.
    creatives = df["creative_id"].unique()
    rng = np.random.default_rng(0)
    test_cr = set(rng.choice(creatives, size=len(creatives) // 4, replace=False))
    te = df["creative_id"].isin(test_cr).to_numpy()
    feature_sets = {
        "length_only": ["creative_duration_s"],
        "length+context": [
            "creative_duration_s",
            "placement_id",
            "website_id",
            "ua_country",
            "ua_os",
            "ua_browser",
            "ua_device",
            "hour_utc",
        ],
        "length+context+viewer_history": [
            "creative_duration_s",
            "placement_id",
            "website_id",
            "ua_country",
            "ua_os",
            "ua_browser",
            "ua_device",
            "hour_utc",
            "user_avg_seconds_played",
        ],
        "all_with_creative_ids": list(X.columns),
    }
    out: dict = {
        "rows": len(df),
        "test_rows": int(te.sum()),
        "test_creatives": len(test_cr),
        "baseline_mae": None,
        "sets": {},
    }
    out["baseline_mae"] = float(np.abs(y[te] - y[~te].mean()).mean())
    for name, cols in feature_sets.items():
        cats = [i for i, col in enumerate(cols) if col in cat]
        m = HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.08,
            categorical_features=cats or None,
            random_state=0,
        ).fit(X.loc[~te, cols], y[~te])
        p = m.predict(X.loc[te, cols])
        ss = ((y[te] - y[te].mean()) ** 2).sum()
        res = {
            "r2": float(1 - ((y[te] - p) ** 2).sum() / ss),
            "mae": float(np.abs(y[te] - p).mean()),
        }
        if name == "length+context+viewer_history":
            sub = rng.choice(np.flatnonzero(te), size=min(60000, int(te.sum())), replace=False)
            imp = permutation_importance(
                m, X.iloc[sub][cols], y[sub], n_repeats=3, random_state=0, scoring="r2"
            )
            res["permutation_importance_r2_drop"] = {
                col: round(float(v), 4)
                for col, v in sorted(
                    zip(cols, imp.importances_mean, strict=True), key=lambda kv: -kv[1]
                )
            }
        out["sets"][name] = res
    return out


if __name__ == "__main__":
    fn = {"overview": overview, "curve": curve, "drivers": drivers, "model": model}[sys.argv[1]]
    print(json.dumps(fn(), indent=1, default=float))
