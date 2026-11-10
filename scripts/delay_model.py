"""Forecast a campaign's final conversions from an early read (Criteo Attribution).

Clicks in days 0-14 are history; clicks in days 15-30 are the campaigns being forecast.
Conversions are tracked for 30 days after each click, so the final count is known.

Each conversion is credited to its last click inside the same period. The log ends at day
30, so a later click can hide an earlier one in history but not in the forecast period.
Picking the last click per period gives both halves the same cut-off.

Forecasts compared, for a read taken `w` after the click:
  global    early count / the all-campaign share of conversions seen by `w` in history
  campaign  early count / the campaign's own share seen by `w` in history, shrunk toward
            the global share when the campaign has few historical conversions
  no_read   test clicks x the campaign's historical conversion rate (ignores the early count)
  blend     average of campaign and no_read

Usage: python scripts/delay_model.py
"""

from __future__ import annotations

import json

import duckdb
import numpy as np

from adperf.config import get_settings

SPLIT_S = 15 * 86400
WINDOWS = {"1 day": 86400, "3 days": 3 * 86400, "7 days": 7 * 86400}
SHRINK = 50  # pseudo-conversions of global behaviour added to each campaign


def main() -> dict:
    c = duckdb.connect(str(get_settings().warehouse_path), read_only=True)
    c.execute("set memory_limit='2000MB'; set threads=1")
    sums = ", ".join(
        f"sum((gap<={s} and test)::int) as te_{i}, sum((gap<={s} and not test)::int) as tr_{i}"
        for i, s in enumerate(WINDOWS.values())
    )
    df = c.execute(f"""
        with last as (
            select campaign_id, ts_offset_s >= {SPLIT_S} as test,
                   conversion_ts_offset_s - ts_offset_s as gap,
                   row_number() over (partition by conversion_id, ts_offset_s >= {SPLIT_S}
                                      order by ts_offset_s desc) as rn
            from staging.stg_criteo_attribution where click=1 and conversion=1),
        conv as (select campaign_id, sum(test::int) as te_final, sum((not test)::int) as tr_final,
                        {sums} from last where rn=1 group by 1),
        clk as (select campaign_id, sum((ts_offset_s >= {SPLIT_S})::int) as te_clicks,
                       sum((ts_offset_s < {SPLIT_S})::int) as tr_clicks
                from staging.stg_criteo_attribution where click=1 group by 1)
        select * from clk join conv using (campaign_id)""").df()
    use = df[(df.te_final >= 50) & (df.tr_clicks >= 500)].reset_index(drop=True)
    out: dict = {
        "campaigns": len(use),
        "share_of_test_conversions": float(use.te_final.sum() / df.te_final.sum()),
    }
    truth = use.te_final.to_numpy(dtype=float)
    no_read = (use.te_clicks * use.tr_final / use.tr_clicks).to_numpy(dtype=float)
    for i, name in enumerate(WINDOWS):
        g = df[f"tr_{i}"].sum() / df.tr_final.sum()
        own = ((use[f"tr_{i}"] + SHRINK * g) / (use.tr_final + SHRINK)).to_numpy()
        early = use[f"te_{i}"].to_numpy(dtype=float)
        forecasts = {
            "global": early / g,
            "campaign": early / own,
            "no_read": no_read,
            "blend": (early / own + no_read) / 2,
        }
        res = {"global_share_seen": float(g)}
        for k, f in forecasts.items():
            err = np.abs(f - truth) / truth
            res[k] = {
                "median_abs_error": float(np.median(err)),
                "mean_abs_error": float(err.mean()),
                "share_off_by_20pct": float((err > 0.2).mean()),
                "total_error": float(f.sum() / truth.sum() - 1),
            }
        out[name] = res
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
