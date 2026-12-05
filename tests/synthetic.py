from __future__ import annotations

import math
from datetime import date, timedelta
from typing import NamedTuple

import pandas as pd

from adperf import engine

EPOCH = date(2026, 1, 1)
DEVICES = ("mobile", "desktop")
IMPRESSIONS_PER_CLICK = {"mobile": 20, "desktop": 30}
SHARE_BY_AGE = (0.40, 0.60, 0.72, 0.80, 0.86, 0.91, 0.95, 1.0)
DAYS_RESTATED = 7


class Campaign(NamedTuple):
    clicks_per_device_per_day: int
    cvr_by_device: dict[str, float]


class CellScale(NamedTuple):
    campaign: str
    device: str
    delivery_day: int
    factor: float


CAMPAIGNS = {
    "c1": Campaign(1000, {"mobile": 0.06, "desktop": 0.03}),
    "c2": Campaign(900, {"mobile": 0.03, "desktop": 0.07}),
    "c3": Campaign(800, {"mobile": 0.05, "desktop": 0.05}),
    "c4": Campaign(700, {"mobile": 0.04, "desktop": 0.04}),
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
    extra_conversions_per_cell: float = 0.0,
    step: CellScale | None = None,
    spike: CellScale | None = None,
) -> list[engine.DatedRows]:
    rows = []
    for t in range(max(0, d - DAYS_RESTATED), d + 1):
        for c, (clicks, _) in CAMPAIGNS.items():
            for dev in DEVICES:
                final = _final(c, dev, t)
                if step and (c, dev) == (step.campaign, step.device) and t >= step.delivery_day:
                    final = round(final * step.factor)
                if spike and (c, dev) == (spike.campaign, spike.device) and t == spike.delivery_day:
                    final = round(final * spike.factor)
                rows.append(
                    {
                        "date": EPOCH + timedelta(days=t),
                        "campaign_id": c,
                        "campaign_name": c.upper(),
                        "device": dev,
                        "clicks": float(clicks),
                        "impressions": float(clicks * IMPRESSIONS_PER_CLICK[dev]),
                        "spend": clicks * 0.5,
                        "conversions": _seen(final, d - t, late if t >= late_from else 1.0)
                        + extra_conversions_per_cell,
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


SLOW_CAMPAIGN_DAYS_TO_CONVERT = 30


def slow_campaign_export(d: int) -> engine.DatedRows:
    rows = []
    for t in range(max(0, d - SLOW_CAMPAIGN_DAYS_TO_CONVERT), d + 1):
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


SEASON_DAILY_UPLOADS = 28


def ingest_seasonal_history(
    con, *, first: date, as_of: date, dip_from: date | None, dip_days: int = 7
) -> None:
    def conversions(t: date) -> float:
        base = 100.0 + 10.0 * ((t.toordinal() * 3) % 5 - 2)
        dipped = dip_from is not None and dip_from <= t < dip_from + timedelta(days=dip_days)
        return round(base * 0.4) if dipped else base

    def frame(date_from: date, date_to: date) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "date": date_from + timedelta(days=i),
                    "campaign_id": c,
                    "campaign_name": c.upper(),
                    "clicks": 2000.0,
                    "spend": 500.0,
                    "conversions": conversions(date_from + timedelta(days=i)),
                }
                for i in range((date_to - date_from).days + 1)
                for c in ("s1", "s2")
            ]
        )

    daily_from = as_of - timedelta(days=SEASON_DAILY_UPLOADS - 1)
    bulk_to = daily_from - timedelta(days=1)
    uploads = [(bulk_to, frame(first, bulk_to))]
    uploads += [
        (d, frame(max(first, d - timedelta(days=DAYS_RESTATED)), d))
        for d in (daily_from + timedelta(days=i) for i in range(SEASON_DAILY_UPLOADS))
    ]
    for known, rows in uploads:
        engine.ingest_rows(
            con,
            rows,
            platform="generic",
            breakdown=engine.TOTAL,
            known_at=known,
            source_file=f"season_{known}.csv",
        )
