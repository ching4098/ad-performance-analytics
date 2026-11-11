"""Which ads are better for whom, when and where: ad x segment interaction tests.

For each (dataset, outcome, segment axis), rows are split into random halves by hash.
On half A we fit an additive model, outcome = grand mean + ad effect + segment effect
(weighted backfitting on cell aggregates, lightly ridged), then estimate each ad x segment
deviation and shrink it by empirical Bayes. Half B scores three predictions:

  additive       grand mean + ad + segment
  interaction    additive + shrunk ad x segment deviation
  shuffled       the same as interaction, but segment labels permuted within each ad on
                 both halves, so any real interaction is destroyed (noise floor)

Reported per axis: share of half-B variance explained by the additive model, extra share
from interactions, the same extra under shuffling, the split-half correlation of raw cell
deviations, and the gain from picking the best ad per segment over one best ad overall.

Usage: python scripts/hte.py <dataset> [--sample N]
Datasets: teads, taobao, avazu, open_bandit, criteo, kuairec
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass

import duckdb
import numpy as np
import pandas as pd

from adperf.config import get_settings

RIDGE = 50.0  # main effects shrink like this many rows of prior at the grand mean
MIN_CELL_PICK = 200  # rows per ad x segment in each half before a cell counts for picking
MIN_ADS_PICK = 3


@dataclass(frozen=True)
class Axis:
    name: str
    expr: str  # SQL for the segment label


@dataclass(frozen=True)
class Spec:
    table: str
    ad: str
    outcomes: dict[str, str]
    axes: tuple[Axis, ...]
    where: str = "true"
    split_key: str = "hash(rowid)"


TEADS_HOUR = "hour(shown_at at time zone 'UTC')"
SPECS: dict[str, Spec] = {
    "teads": Spec(
        table="staging.stg_teads_watchtime",
        ad="creative_id",
        outcomes={
            "seconds": "seconds_played::double",
            "still_at_5s": "(seconds_played >= 5)::double",
            "completed": "(seconds_played >= creative_duration_s)::double",
        },
        axes=(
            Axis("country", "ua_country"),
            Axis("device", "ua_device"),
            Axis("os", "ua_os"),
            Axis("hour_utc", TEADS_HOUR),
            Axis(
                "viewer_history",
                "coalesce(ntile(5) over (partition by user_avg_seconds_played is null order by user_avg_seconds_played)::varchar, 'first view')",
            ),
            Axis("website", "website_id::varchar"),
            Axis("placement", "placement_id::varchar"),
            Axis("country_x_device", "ua_country || '/' || ua_device"),
        ),
        split_key="hash(auction_id)",
    ),
    # Uniform-random item choice, so item x segment effects here are causal.
    "open_bandit": Spec(
        table="staging.stg_open_bandit",
        ad="campaign || ':' || item_id::varchar",
        outcomes={"click": "click::double"},
        axes=(
            Axis("user_feature_0", "user_feature_0"),
            Axis("user_feature_1", "user_feature_1"),
            Axis("user_feature_2", "user_feature_2"),
            Axis("user_feature_3", "user_feature_3"),
            Axis("position", "position::varchar"),
            Axis("hour", "hour(shown_at)::varchar"),
            Axis("weekday", "dayname(shown_at)"),
        ),
        where="policy = 'random'",
        split_key="hash(shown_at, item_id, position, user_feature_0, user_feature_1)",
    ),
    # Taobao display ads, 8 days in 2017. Who: Alibaba user profile; where: pid (2 slots).
    "taobao": Spec(
        table="(select label, features['adgroup_id'] as adgroup_id, features['cate_id'] as cate_id, features['brand'] as brand,"
        " features['userid'] as userid, features['final_gender_code'] as gender,"
        " features['age_level'] as age_level, features['pvalue_level'] as consumption,"
        " features['shopping_level'] as shopping_depth, features['occupation'] as student,"
        " features['new_user_class_level'] as city_tier, features['pid'] as pid"
        " from staging.stg_ctr_taobaoad_x1) t",
        ad="adgroup_id",
        outcomes={"click": "label::double"},
        axes=(
            Axis("gender", "gender"),
            Axis("age", "age_level"),
            Axis("consumption", "consumption"),
            Axis("shopping_depth", "shopping_depth"),
            Axis("student", "student"),
            Axis("city_tier", "city_tier"),
            Axis("slot", "pid"),
            Axis("gender_x_age", "gender || '/' || age_level"),
        ),
        split_key="hash(userid)",
    ),
    # Every user in the small matrix watched every video: no exposure bias at all.
    "kuairec": Spec(
        table="(select i.user_id, i.video_id, least(try_cast(i.watch_ratio as double), 2.0) as wr,"
        " try_cast(i.time as timestamp) as ts, u.gender, u.age_range,"
        " u.fre_city_level, u.phone_brand, u.user_active_degree"
        " from raw.kuairec i join (select user_id, gender, age_range, fre_city_level,"
        " phone_brand, user_active_degree from raw.kuairec"
        " where _part = 'users_raw-train-0000') u using (user_id)"
        " where i._part = 'interactions_small-train-0000') k",
        ad="video_id",
        outcomes={"watch_ratio": "wr", "watched_half": "(wr >= 0.5)::double"},
        axes=(
            Axis("gender", "gender"),
            Axis("age", "age_range"),
            Axis("city_tier", "fre_city_level"),
            Axis("phone_brand", "phone_brand"),
            Axis("activity", "user_active_degree"),
            Axis("hour", "hour(ts)::varchar"),
        ),
        split_key="hash(user_id, video_id)",
    ),
    "criteo": Spec(
        table="staging.stg_criteo_attribution",
        ad="campaign_id",
        outcomes={"click": "click::double", "conversion": "conversion::double"},
        axes=(
            *tuple(Axis(f"cat{i}", f"cat{i}::varchar") for i in range(1, 10)),
            Axis("hour", "((ts_offset_s // 3600) % 24)::varchar"),
            Axis("day_of_week", "((ts_offset_s // 86400) % 7)::varchar"),
        ),
        split_key="hash(user_id)",
    ),
}


def load_cells(
    c: duckdb.DuckDBPyConnection, spec: Spec, y: str, axis: Axis, sample: int | None, shuffle: bool
) -> pd.DataFrame:
    src = f"(select * from {spec.table} where {spec.where}"
    src += f" using sample reservoir({sample} rows) repeatable (1))" if sample else ")"
    seg = axis.expr
    if shuffle:
        # Permute segment labels within each ad: keeps each ad's segment mix, kills pairing.
        seg = "first_value(seg0) over (partition by ad order by hash(rid, 7))"
        inner = (
            f"select {spec.ad} as ad, coalesce(({axis.expr})::varchar, '(missing)') as seg0, {y} as y, "
            f"{spec.split_key} % 4 as q, row_number() over () as rid from {src}"
        )
        shuffled = (
            f"select ad, y, q, seg0 as orig, rid, "
            f"lead(seg0) over (partition by ad order by hash(rid, 7)) as nxt, "
            f"first_value(seg0) over (partition by ad order by hash(rid, 7)) as fst "
            f"from ({inner})"
        )
        rows = f"select ad, coalesce(nxt, fst) as seg, y, q from ({shuffled})"
    else:
        rows = (
            f"select {spec.ad} as ad, coalesce(({seg})::varchar, '(missing)') as seg, {y} as y, "
            f"{spec.split_key} % 4 as q from {src}"
        )
    return c.execute(f"""
        select ad::varchar as ad, seg, q, count(*)::double as n,
               sum(y) as sy, sum(y * y) as syy
        from ({rows}) where y is not null and ad is not null
        group by all""").df()


def fit_additive(cells: pd.DataFrame, iters: int = 30) -> tuple[float, pd.Series, pd.Series]:
    n, mean = cells["n"].to_numpy(), (cells["sy"] / cells["n"]).to_numpy()
    mu = float((cells["sy"].sum()) / n.sum())
    ad_idx, ads = pd.factorize(cells["ad"])
    seg_idx, segs = pd.factorize(cells["seg"])
    a, s = np.zeros(len(ads)), np.zeros(len(segs))
    for _ in range(iters):
        r = n * (mean - mu - s[seg_idx])
        a = np.bincount(ad_idx, r, len(ads)) / (np.bincount(ad_idx, n, len(ads)) + RIDGE)
        r = n * (mean - mu - a[ad_idx])
        s = np.bincount(seg_idx, r, len(segs)) / (np.bincount(seg_idx, n, len(segs)) + RIDGE)
    return mu, pd.Series(a, index=ads), pd.Series(s, index=segs)


def _sum(cells: pd.DataFrame) -> pd.DataFrame:
    return cells.groupby(["ad", "seg"])[["n", "sy", "syy"]].sum()


def _predict(fit_on: pd.DataFrame, at: pd.MultiIndex, tau2: float, within: float) -> np.ndarray:
    mu, a, s = fit_additive(fit_on.reset_index())
    add_fit = (
        mu
        + a.reindex(fit_on.index.get_level_values(0)).to_numpy()
        + s.reindex(fit_on.index.get_level_values(1)).to_numpy()
    )
    dev = fit_on["sy"] / fit_on["n"] - add_fit
    shrunk = dev * tau2 / (tau2 + within / fit_on["n"]) if tau2 > 0 else 0 * dev
    base = (
        mu
        + a.reindex(at.get_level_values(0)).fillna(0).to_numpy()
        + s.reindex(at.get_level_values(1)).fillna(0).to_numpy()
    )
    return base + shrunk.reindex(at).fillna(0).to_numpy()


def choose_tau2(q0: pd.DataFrame, q1: pd.DataFrame, within: float) -> float:
    """Interaction variance chosen by two-fold cross-validation inside half A."""
    q0, q1 = _sum(q0), _sum(q1)
    grid = [0.0] + [within * f for f in (1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2)]
    best, best_sse = 0.0, np.inf
    for t in grid:
        sse = 0.0
        for fit_on, test in ((q0, q1), (q1, q0)):
            p = _predict(fit_on, test.index, t, within)
            sse += float((test["syy"] - 2 * p * test["sy"] + test["n"] * p * p).sum())
        if sse < best_sse:
            best, best_sse = t, sse
    return best


def evaluate(cells: pd.DataFrame) -> dict:
    A = _sum(cells[cells["q"] < 2])
    B = _sum(cells[cells["q"] >= 2])
    mu, a, s = fit_additive(A.reset_index())

    def additive(idx: pd.MultiIndex) -> np.ndarray:
        ad = a.reindex(idx.get_level_values(0)).fillna(0).to_numpy()
        sg = s.reindex(idx.get_level_values(1)).fillna(0).to_numpy()
        return mu + ad + sg

    within = (A["syy"].sum() - (A["sy"] ** 2 / A["n"]).sum()) / (A["n"].sum() - len(A))
    tau2 = choose_tau2(cells[cells["q"] == 0], cells[cells["q"] == 1], within)
    dev = (A["sy"] / A["n"]).to_numpy() - additive(A.index)
    sampling = within / A["n"].to_numpy()
    shrunk = pd.Series(dev * tau2 / (tau2 + sampling), index=A.index)

    # Score on B via cell aggregates: SSE = syy - 2 p sy + n p^2.
    nB, syB, syyB = B["n"].to_numpy(), B["sy"].to_numpy(), B["syy"].to_numpy()
    sse = lambda p: float((syyB - 2 * p * syB + nB * p * p).sum())  # noqa: E731
    muB = syB.sum() / nB.sum()
    sst = sse(np.full(len(B), muB))
    p_add = additive(B.index)
    p_int = p_add + shrunk.reindex(B.index).fillna(0).to_numpy()
    r2_add, r2_int = 1 - sse(p_add) / sst, 1 - sse(p_int) / sst

    # Split-half agreement of raw deviations, cells with enough rows in both halves.
    both = A.add_suffix("_a").join(B.add_suffix("_b"), how="inner")
    both = both[(both["n_a"] >= MIN_CELL_PICK) & (both["n_b"] >= MIN_CELL_PICK)]
    if len(both) >= 10:
        da = both["sy_a"] / both["n_a"] - additive(both.index)
        db = both["sy_b"] / both["n_b"] - additive(both.index)
        corr = float(np.corrcoef(da, db)[0, 1])
    else:
        corr = None

    # Pick the best ad per segment on A, value it on B, against one best ad for everyone.
    pick = both.reset_index()
    pick["pred_a"] = pick["sy_a"] / pick["n_a"]
    pick["val_b"] = pick["sy_b"] / pick["n_b"]
    eligible = pick.groupby("seg").filter(lambda g: len(g) >= MIN_ADS_PICK)
    gain = None
    if len(eligible):
        overall = eligible.groupby("ad").apply(
            lambda g: g["sy_a"].sum() / g["n_a"].sum(), include_groups=False
        )
        rows = []
        for _seg, g in eligible.groupby("seg"):
            per_seg = g.loc[g["pred_a"].idxmax()]
            global_ad = overall.loc[g["ad"]].idxmax()
            glob = g.set_index("ad").loc[global_ad]
            rows.append(
                (
                    g["n_b"].sum(),
                    per_seg["val_b"],
                    glob["val_b"],
                    g["val_b"].mean(),
                    per_seg["ad"] != global_ad,
                )
            )
        w, per, glo, avg, differs = map(np.array, zip(*rows, strict=True))
        gain = {
            "segments": len(rows),
            "segments_where_pick_differs": float(differs.mean()),
            "per_segment_pick": float(np.average(per, weights=w)),
            "one_global_pick": float(np.average(glo, weights=w)),
            "average_eligible_ad": float(np.average(avg, weights=w)),
        }
    return {
        "cells_a": len(A),
        "segments": int(A.index.get_level_values(1).nunique()),
        "rows_b": int(nB.sum()),
        "r2_additive": r2_add,
        "r2_extra_interaction": r2_int - r2_add,
        "tau": float(np.sqrt(tau2)),
        "split_half_corr": corr,
        "pick": gain,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", choices=sorted(SPECS))
    ap.add_argument("--sample", type=int, default=None)
    ap.add_argument("--outcome", default=None)
    ap.add_argument("--ad", default=None, help="override the ad column, e.g. cate_id")
    ap.add_argument("--seed", type=int, default=0, help="salt for the random split")
    args = ap.parse_args()
    spec = SPECS[args.dataset]
    if args.ad:
        spec = Spec(spec.table, args.ad, spec.outcomes, spec.axes, spec.where, spec.split_key)
    if args.seed:
        key = spec.split_key.removesuffix(")") + f", {args.seed})"
        spec = Spec(spec.table, spec.ad, spec.outcomes, spec.axes, spec.where, key)
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='12GB'")
    out: dict = {}
    for oname, y in spec.outcomes.items():
        if args.outcome and oname != args.outcome:
            continue
        for axis in spec.axes:
            real = evaluate(load_cells(c, spec, y, axis, args.sample, shuffle=False))
            null = evaluate(load_cells(c, spec, y, axis, args.sample, shuffle=True))
            real["r2_extra_shuffled"] = null["r2_extra_interaction"]
            real["split_half_corr_shuffled"] = null["split_half_corr"]
            out[f"{oname}/{axis.name}"] = real
            print(
                f"{oname:<12} {axis.name:<18} add {real['r2_additive']:.4f}  "
                f"+int {real['r2_extra_interaction']:+.4f}  (shuffled "
                f"{real['r2_extra_shuffled']:+.4f})  corr {real['split_half_corr']} (shuffled {real['split_half_corr_shuffled']})  tau {real['tau']:.4f}",
                flush=True,
            )
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
