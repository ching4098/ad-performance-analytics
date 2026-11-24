"""Google Merchandise Store GA4 sample (Nov 2020 to Jan 2021). Prints JSON.

Usage: python scripts/ga4.py {overview|channels|delay|countries}
  overview   users, sessions, purchases, revenue, and the checkout funnel
  channels   funnel and revenue per user by first-touch channel and device
  delay      days and sessions from a user's first visit to their first purchase
  countries  user conversion rate by country

Traffic source in this export is the channel that first brought the user, not the one
behind each session; per-session source is missing on almost every event. So these
compare channels by the users they acquired, not by the sessions they drove.
"""

from __future__ import annotations

import json
import sys

import duckdb

from adperf.config import get_settings

CHANNEL = """case
    when traffic_medium = 'cpc' then 'paid search'
    when traffic_medium = 'organic' then 'organic search'
    when traffic_medium = '(none)' then 'direct'
    when traffic_medium = 'referral' then 'referral'
    when traffic_medium = '(data deleted)' then 'deleted'
    else 'other' end"""


def con() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='8GB'")
    c.execute(f"""
        create temp table u as
        select user_pseudo_id,
               any_value({CHANNEL}) as channel,
               any_value(device_category) as device,
               any_value(geo_country) as country,
               min(event_date) as first_seen,
               count(distinct session_key) as sessions,
               max((event_name = 'view_item')::int) as viewed_item,
               max((event_name = 'begin_checkout')::int) as began_checkout,
               max((event_name = 'add_payment_info')::int) as added_payment,
               max((event_name = 'purchase')::int) as purchased,
               coalesce(sum(purchase_revenue_usd) filter (where event_name = 'purchase'), 0)
                   as revenue
        from staging.stg_ga4_events group by 1""")
    return c


def rows(c: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cur = c.execute(sql)
    cols = [d[0] for d in cur.description]
    return [
        {k: (round(v, 5) if isinstance(v, float) else v) for k, v in zip(cols, r, strict=True)}
        for r in cur.fetchall()
    ]


FUNNEL = """count(*) as users,
    avg(viewed_item) as viewed_item, avg(began_checkout) as began_checkout,
    avg(added_payment) as added_payment, avg(purchased) as purchased,
    sum(revenue) / count(*) as revenue_per_user,
    sum(revenue) / nullif(sum(purchased), 0) as revenue_per_buyer,
    avg(sessions) as sessions_per_user"""


def overview() -> dict:
    c = con()
    return {
        "range": rows(
            c,
            "select min(event_date) as first, max(event_date) as last, "
            "count(*) as events from staging.stg_ga4_events",
        )[0],
        "users": rows(c, f"select {FUNNEL}, sum(revenue) as revenue from u")[0],
        "sessions": rows(
            c,
            """
            select count(distinct session_key) as sessions,
                   count(distinct session_key) filter (where event_name = 'purchase')
                       as purchase_sessions,
                   count(distinct transaction_id) as transactions
            from staging.stg_ga4_events""",
        )[0],
        "step_conversion": rows(
            c,
            """
            select sum(began_checkout) / sum(viewed_item) as view_to_checkout,
                   sum(added_payment) / sum(began_checkout) as checkout_to_payment,
                   sum(purchased) / sum(added_payment) as payment_to_purchase
            from u""",
        )[0],
    }


def channels() -> dict:
    c = con()
    return {
        "by_channel": rows(c, f"select channel, {FUNNEL} from u group by 1 order by users desc"),
        "by_device": rows(c, f"select device, {FUNNEL} from u group by 1 order by users desc"),
        "purchase_rate_ci95": rows(
            c,
            """
            select channel, count(*) as users, avg(purchased) as rate,
                   1.96 * sqrt(avg(purchased) * (1 - avg(purchased)) / count(*)) as ci95
            from u group by 1 order by users desc""",
        ),
    }


def delay() -> dict:
    """Users first seen in November, followed until 31 January: at least 61 days."""
    c = con()
    c.execute("""
        create temp table p as
        with first_touch as (
            select user_pseudo_id, min(user_first_touch_ts) as ft
            from raw.ga4_events group by 1),
        first_buy as (
            select e.user_pseudo_id, min(e.event_ts) as bought,
                   arg_min(json_extract(e.event_params_json, '$[*]'), e.event_ts) as params
            from staging.stg_ga4_events e where e.event_name = 'purchase' group by 1)
        select b.user_pseudo_id, f.ft, b.bought,
               date_diff('second', f.ft, b.bought) / 86400.0 as days,
               u.sessions, u.channel
        from first_buy b join first_touch f using (user_pseudo_id)
        join u using (user_pseudo_id)
        where f.ft >= timestamp '2020-11-01' and f.ft < timestamp '2020-12-01'""")
    sess = c.execute("""
        select e.user_pseudo_id,
               min(cast(json_extract_string(kv, '$.value.int_value') as int)) as session_number
        from staging.stg_ga4_events e, unnest(from_json(e.event_params_json, '["json"]')) t(kv)
        where e.event_name = 'purchase' and json_extract_string(kv, '$.key') = 'ga_session_number'
        group by 1""").df()
    c.register("sess", sess)
    return {
        "buyers": rows(
            c,
            """
            select count(*) as buyers, median(days) as median_days,
                   quantile_cont(days, 0.75) as p75_days, quantile_cont(days, 0.9) as p90_days,
                   avg((days <= 1/24.0)::int) as within_1h, avg((days <= 1)::int) as within_1d,
                   avg((days <= 7)::int) as within_7d, avg((days <= 30)::int) as within_30d
            from p""",
        )[0],
        "session_of_first_purchase": rows(
            c,
            """
            select least(s.session_number, 5) as session_number, count(*) as buyers
            from p join sess s using (user_pseudo_id) group by 1 order by 1""",
        ),
        "by_channel": rows(
            c,
            """
            select channel, count(*) as buyers, median(days) as median_days,
                   avg((days <= 1)::int) as within_1d
            from p group by 1 order by buyers desc""",
        ),
    }


def countries() -> dict:
    c = con()
    return {
        "by_country": rows(
            c,
            f"""
        select country, {FUNNEL},
               1.96 * sqrt(avg(purchased) * (1 - avg(purchased)) / count(*)) as ci95
        from u group by 1 order by users desc limit 15""",
        )
    }


if __name__ == "__main__":
    fn = {"overview": overview, "channels": channels, "delay": delay, "countries": countries}[
        sys.argv[1]
    ]
    print(json.dumps(fn(), indent=1, default=str))
