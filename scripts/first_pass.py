"""First-pass descriptive analysis over the public datasets in the warehouse.

Usage: python scripts/first_pass.py {criteo|kuairec|taobao|lambda}
Prints JSON. Read-only; run `adperf fetch/load/build` first.
"""

from __future__ import annotations

import json
import sys

import duckdb

from adperf.config import get_settings


def con() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='2500MB'; set threads=1; set preserve_insertion_order=false")
    return c


def rows(c: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cur = c.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def criteo() -> dict:
    c = con()
    t = "staging.stg_criteo_attribution"
    out: dict = {}
    out["overall"] = rows(
        c,
        f"""
        select count(*) impressions, count(distinct user_id) users,
               count(distinct campaign_id) campaigns, avg(click) ctr,
               sum(cost) as cost, count(distinct case when conversion=1 then conversion_id end) conversions,
               count(distinct case when attributed=1 then conversion_id end) attributed_conversions
        from {t}""",
    )[0]
    # Touchpoints = clicked impressions that belong to a conversion path.
    c.execute(f"""
        create temp table tp as
        select conversion_id, campaign_id, ts_offset_s, conversion_ts_offset_s,
               row_number() over (partition by conversion_id order by ts_offset_s) rn,
               count(*) over (partition by conversion_id) n,
               conversion_ts_offset_s - ts_offset_s gap_s
        from {t} where conversion=1 and click=1""")
    out["paths"] = rows(
        c,
        """
        select count(*) paths, avg(n) mean_clicks, median(n) median_clicks,
               avg((n>1)::int) share_multi_click, quantile_cont(n, 0.9) p90_clicks,
               avg(n_campaigns) mean_campaigns, avg((n_campaigns>1)::int) share_multi_campaign
        from (select conversion_id, max(n) n, count(distinct campaign_id) n_campaigns
              from tp group by 1)""",
    )[0]
    out["delay_last_click_to_conversion_days"] = rows(
        c,
        """
        select median(gap_s)/86400 as median, quantile_cont(gap_s,0.75)/86400 p75,
               quantile_cont(gap_s,0.9)/86400 p90,
               avg((gap_s<=3600)::int) within_1h, avg((gap_s<=86400)::int) within_1d,
               avg((gap_s<=7*86400)::int) within_7d
        from tp where rn=n""",
    )[0]
    # Credit per campaign under four rules. Time decay: half-life 7 days.
    c.execute("""
        create temp table credit as
        with w as (select *, pow(0.5, gap_s/(7*86400.0)) d from tp),
             s as (select *, sum(d) over (partition by conversion_id) ds from w)
        select campaign_id,
               sum((rn=n)::int) last_click, sum((rn=1)::int) first_click,
               sum(1.0/n) linear, sum(d/ds) time_decay
        from s group by 1""")
    out["attribution_rule_agreement"] = rows(
        c,
        """
        select count(*) campaigns,
               corr(last_click, linear) pearson_last_vs_linear,
               corr(last_click, first_click) pearson_last_vs_first,
               avg(abs(linear-last_click)/greatest(last_click,1)) mean_abs_rel_shift_linear,
               avg(abs(first_click-last_click)/greatest(last_click,1)) mean_abs_rel_shift_first,
               avg((abs(first_click-last_click)/greatest(last_click,1) > 0.2)::int)
                   share_campaigns_shift_gt20pct_first,
               avg((abs(linear-last_click)/greatest(last_click,1) > 0.1)::int)
                   share_campaigns_shift_gt10pct_linear
        from credit where last_click >= 50""",
    )[0]
    out["top10_campaigns_by_last_click"] = rows(
        c,
        """
        select campaign_id, last_click, first_click, round(linear,1) linear,
               round(time_decay,1) time_decay
        from credit order by last_click desc limit 10""",
    )
    return out


def kuairec() -> dict:
    c = con()
    t = "staging.stg_kuairec_watch"
    small = f"(select * from {t} where matrix like 'interactions_small%' and video_duration_ms>0)"
    out: dict = {}
    out["small_matrix"] = rows(
        c,
        f"""
        select count(*) as views, count(distinct user_id) users, count(distinct video_id) videos,
               count(*)::double/(count(distinct user_id)*count(distinct video_id)) density,
               median(watch_ratio) median_ratio, avg(watch_ratio) mean_ratio,
               avg((watch_ratio<0.1)::int) quit_before_10pct,
               avg((watch_ratio<0.25)::int) quit_before_25pct,
               avg((watch_ratio<0.5)::int) quit_before_50pct,
               avg((watch_ratio>=1)::int) watched_full, avg((watch_ratio>=2)::int) rewatched,
               avg((play_duration_ms<3000)::int) left_within_3s,
               avg((play_duration_ms<5000)::int) left_within_5s
        from {small}""",
    )[0]
    out["by_video_length"] = rows(
        c,
        f"""
        select case when video_duration_ms<7000 then '1: <7s'
                    when video_duration_ms<10000 then '2: 7-10s'
                    when video_duration_ms<15000 then '3: 10-15s'
                    when video_duration_ms<30000 then '4: 15-30s'
                    when video_duration_ms<60000 then '5: 30-60s' else '6: 60s+' end as length,
               count(*) as views, median(play_duration_ms)/1000 median_play_s,
               median(watch_ratio) median_ratio, avg((watch_ratio>=1)::int) watched_full,
               avg((play_duration_ms<5000)::int) left_within_5s
        from {small} group by 1 order by 1""",
    )
    out["user_spread_quit_before_25pct"] = rows(
        c,
        f"""
        select quantile_cont(r,0.1) p10, quantile_cont(r,0.5) p50, quantile_cont(r,0.9) p90,
               min(r) as min, max(r) as max
        from (select user_id, avg((watch_ratio<0.25)::int) r from {small} group by 1)""",
    )[0]
    out["video_spread_quit_before_25pct"] = rows(
        c,
        f"""
        select quantile_cont(r,0.1) p10, quantile_cont(r,0.5) p50, quantile_cont(r,0.9) p90
        from (select video_id, avg((watch_ratio<0.25)::int) r from {small} group by 1)""",
    )[0]
    # Share of variance in the early-quit flag explained by user vs by video (one-way, eta^2).
    out["early_quit_variance_share"] = rows(
        c,
        f"""
        with b as (select user_id, video_id, (watch_ratio<0.25)::int q from {small}),
             g as (select avg(q) m, var_pop(q) v from b),
             u as (select avg(q) mu, count(*) n from b group by user_id),
             i as (select avg(q) mi, count(*) n from b group by video_id)
        select (select sum(n*pow(mu-m,2)) from u, g)/(select count(*)*any_value(v) from b, g) by_user,
               (select sum(n*pow(mi-m,2)) from i, g)/(select count(*)*any_value(v) from b, g) by_video
        """,
    )[0]
    return out


def taobao() -> dict:
    c = con()
    t = "raw.reczoo_taobaoad_x1"
    out: dict = {
        "overall": rows(
            c,
            f"select count(*) impressions, avg(clk::int) ctr, count(distinct userid) users, count(distinct adgroup_id) ads from {t}",
        )[0]
    }
    for col in [
        "final_gender_code",
        "age_level",
        "pvalue_level",
        "shopping_level",
        "occupation",
        "pid",
    ]:
        out[col] = rows(
            c,
            f"""
            select {col}::varchar as level, count(*) impressions, round(avg(clk::int)*100,3) ctr_pct,
                   round(1.96*sqrt(avg(clk::int)*(1-avg(clk::int))/count(*))*100,3) ci95_pct
            from {t} group by 1 order by 1""",
        )
    out["price_decile"] = rows(
        c,
        f"""
        select d as decile, count(*) impressions, round(avg(clk)*100,3) ctr_pct from
        (select clk::int clk, ntile(10) over (order by price::double) d from {t}) group by 1 order by 1""",
    )
    out["age_x_gender"] = rows(
        c,
        f"""
        select age_level::varchar as age, final_gender_code::varchar as gender, count(*) impressions,
               round(avg(clk::int)*100,3) ctr_pct
        from {t} group by 1,2 having count(*)>50000 order by 4 desc""",
    )
    return out


def lam() -> dict:
    c = con()
    c.execute("""
        create temp table l as
        select recall_score::double recall, ad_details.Pace pace, ad_details.Orientation orient,
               try_cast(regexp_extract(ad_details.Duration, '([0-9.]+)', 1) as double) dur_s,
               len(ad_details.Scenes) scenes, ad_details.Brand brand
        from staging.stg_lambda_memorability""")
    out: dict = {
        "overall": rows(
            c,
            "select count(*) ads, count(distinct brand) brands, avg(recall) mean_recall, stddev(recall) sd, min(recall) min, max(recall) max, median(dur_s) median_dur_s from l",
        )[0]
    }
    out["by_pace"] = rows(
        c,
        "select pace, count(*) n, round(avg(recall),3) recall, round(1.96*stddev(recall)/sqrt(count(*)),3) ci95 from l group by 1 order by 2 desc",
    )
    out["by_orientation"] = rows(
        c,
        "select orient, count(*) n, round(avg(recall),3) recall, round(1.96*stddev(recall)/sqrt(count(*)),3) ci95 from l group by 1 order by 2 desc",
    )
    out["by_duration"] = rows(
        c,
        """
        select case when dur_s<=15 then '1: <=15s' when dur_s<=30 then '2: 16-30s'
                    when dur_s<=60 then '3: 31-60s' when dur_s is null then '9: unknown' else '4: 60s+' end dur,
               count(*) n, round(avg(recall),3) recall, round(1.96*stddev(recall)/sqrt(count(*)),3) ci95
        from l group by 1 order by 1""",
    )
    out["corr"] = rows(
        c,
        "select corr(recall, dur_s) recall_vs_duration, corr(recall, scenes) recall_vs_scene_count, corr(recall, scenes/nullif(dur_s,0)) recall_vs_scenes_per_s from l",
    )[0]
    return out


if __name__ == "__main__":
    fn = {"criteo": criteo, "kuairec": kuairec, "taobao": taobao, "lambda": lam}[sys.argv[1]]
    print(json.dumps(fn(), indent=1, default=float))
