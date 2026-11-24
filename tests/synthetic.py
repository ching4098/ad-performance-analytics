"""Synthetic daily exports with a known conversion delay, for engine tests.

Day d's export restates delivery days d-7..d in two cuts: totals, and by device. Each
day's conversions arrive along `SHARE_BY_AGE`. From delivery day `late_from` on they arrive
later (`late` > 1), so a curve learned from earlier days runs low and calibration has
something to correct.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import pandas as pd

from adperf import engine

EPOCH = date(2026, 1, 1)
DEVICES = ("mobile", "desktop")
SHARE_BY_AGE = (0.40, 0.60, 0.72, 0.80, 0.86, 0.91, 0.95, 1.0)
CAMPAIGNS = {  # campaign -> (clicks per device per day, cvr by device)
    "c1": (1000, {"mobile": 0.06, "desktop": 0.03}),
    "c2": (900, {"mobile": 0.03, "desktop": 0.07}),
    "c3": (800, {"mobile": 0.05, "desktop": 0.05}),
    "c4": (700, {"mobile": 0.04, "desktop": 0.04}),
}


def _final(campaign: str, device: str, t: int) -> float:
    clicks, cvr = CAMPAIGNS[campaign]
    wobble = 1 + 0.1 * (((t * 7 + len(campaign) + len(device)) % 5) - 2) / 2
    return round(clicks * cvr[device] * wobble)


def _seen(final: float, age: int, late: float) -> float:
    share = SHARE_BY_AGE[min(age, len(SHARE_BY_AGE) - 1)]
    return float(round(final * min(1.0, share**late)))


def day_exports(
    d: int,
    *,
    late: float = 1.0,
    late_from: int = 0,
    bump: float = 0.0,
    step: tuple[str, str, int, float] | None = None,
    spike: tuple[str, str, int, float] | None = None,
) -> list[engine.DatedRows]:
    """The two exports known on day d. `bump` adds conversions to every cell (to alter data).
    `step` = (campaign, device, from_day, factor) scales that cell's conversions from that
    delivery day on, a shift for change detection to find. `spike`, the same, scales one
    delivery day only."""
    rows = []
    for t in range(max(0, d - 7), d + 1):
        for c, (clicks, _) in CAMPAIGNS.items():
            for dev in DEVICES:
                final = _final(c, dev, t)
                if step and (c, dev) == step[:2] and t >= step[2]:
                    final = round(final * step[3])
                if spike and (c, dev) == spike[:2] and t == spike[2]:
                    final = round(final * spike[3])
                rows.append(
                    {
                        "date": EPOCH + timedelta(days=t),
                        "campaign_id": c,
                        "campaign_name": c.upper(),
                        "device": dev,
                        "clicks": float(clicks),
                        "impressions": float(clicks * (20 if dev == "mobile" else 30)),
                        "spend": clicks * 0.5,
                        "conversions": _seen(final, d - t, late if t >= late_from else 1.0) + bump,
                    }
                )
    by_device = pd.DataFrame(rows)
    measures = ["clicks", "impressions", "spend", "conversions"]
    totals = by_device.groupby(["date", "campaign_id", "campaign_name"], as_index=False)[
        measures
    ].sum()
    known = EPOCH + timedelta(days=d)
    return [
        engine.DatedRows(known, "generic", engine.TOTAL, totals, f"total_{d}.csv"),
        engine.DatedRows(
            known, "generic", engine.Breakdown(("device",)), by_device, f"device_{d}.csv"
        ),
    ]


def slow_campaign_export(d: int) -> engine.DatedRows:
    """Day d's total export for one campaign whose conversions take 30 days to arrive (about
    three quarters by day 7), restating delivery days d-30..d."""
    rows = []
    for t in range(max(0, d - 30), d + 1):
        final = 50.0 + 10.0 * ((t * 3) % 5 - 2)
        share = (1 - math.exp(-(min(d - t, 29) + 1) / 5)) / (1 - math.exp(-6))
        rows.append(
            {
                "date": EPOCH + timedelta(days=t),
                "campaign_id": "s1",
                "campaign_name": "Spring sale",
                "clicks": 1000.0,
                "spend": 400.0,
                "conversions": float(round(final * share)),
            }
        )
    return engine.DatedRows(
        EPOCH + timedelta(days=d), "generic", engine.TOTAL, pd.DataFrame(rows), f"spring_{d}.csv"
    )


def ingest_day(con, d: int, **kw) -> None:
    for s in day_exports(d, **kw):
        engine.ingest_rows(
            con,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
        )


def day(d: int) -> date:
    return EPOCH + timedelta(days=d)
