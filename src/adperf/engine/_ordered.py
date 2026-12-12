from __future__ import annotations

from collections.abc import Sequence

CELL_KEY = ("platform", "account_key", "campaign_key", "ad_key", "breakdown", "segment", "date")


def ordered_sum(expr: str, *, key: Sequence[str] = CELL_KEY, prefix: str = "") -> str:
    order = ", ".join(prefix + column for column in key)
    return f"sum({expr} ORDER BY {order})"
