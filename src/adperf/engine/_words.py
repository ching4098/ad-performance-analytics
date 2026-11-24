"""How numbers read in the engine's sentences."""

from __future__ import annotations

from ._types import Metric


def _n(x: object) -> str:
    return f"{float(x):,.0f}"  # type: ignore[arg-type]


def _pct(x: object) -> str:
    return f"{float(x):.2%}"  # type: ignore[arg-type]


def _money(x: object) -> str:
    return f"{float(x):,.2f}"  # type: ignore[arg-type]


def _value(metric: Metric, x: float) -> str:
    return _money(x) if metric is Metric.CPA else _pct(x)
