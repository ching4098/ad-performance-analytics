"""Self-correction: what past scores say about the next answer. Pure.

Calibration is not stored state. It is a function of the scores observable before the run
date, recomputed on every run, and the values used are stamped on each estimate row.

Each (analysis, stratum) gets a bias and a range multiplier, as before. On top, each
(analysis, size band) gets a range multiplier learned across that analysis's strata: one
setting per stratum ran wide on small cells and narrow on large ones
(docs/findings/2026-11-calibration.md). Ranges are measured on the count of events a
forecast stands for, so a rate's range moves the way its click count would.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, field, replace
from typing import Literal

import numpy as np

from ._types import (
    IDENTITY,
    AnalysisKey,
    CalibrationUsed,
    Finding,
    Interval,
    Metric,
    Score,
    ScorecardRow,
)

#: Scores a stratum or a size band needs before it is corrected; fewer means no change.
MIN_SCORED = 20
#: A fit is shrunk toward no change by n / (n + SHRINK).
SHRINK = 30.0
#: Size bands by expected events: under 1, 1 to 5, 5 to 25, 25 to 100, 100 to 1,000, more.
SIZE_EDGES = (1.0, 5.0, 25.0, 100.0, 1000.0)
SIZE_BANDS = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")
UNKNOWN_SIZE = "unsized"


def size_band(events: float | None) -> str:
    """The band of a forecast's expected events. Forecasts logged before sizes were
    recorded are `unsized` and get no size correction."""
    return UNKNOWN_SIZE if events is None else SIZE_BANDS[bisect_right(SIZE_EDGES, events)]


@dataclass(frozen=True)
class Calibration:
    """Correction per (analysis, stratum), and a range multiplier per (analysis, size band).
    A missing key means no change."""

    by_stratum: dict[tuple[AnalysisKey, str], CalibrationUsed]
    by_size: dict[tuple[AnalysisKey, str], float] = field(default_factory=dict)

    def for_(self, analysis: AnalysisKey, stratum: str, events: float | None) -> CalibrationUsed:
        used = self.by_stratum.get((analysis, stratum), IDENTITY)
        factor = self.by_size.get((analysis, size_band(events)), 1.0)
        if used.n_scored < MIN_SCORED:
            return used  # the size factor refines a stratum's correction, never starts one
        return replace(used, widen=max(used.widen * factor, 0.05))


# A value maps to the events it stands for, and ranges are measured in log(events + 0.5).
_COUNT, _RATE, _PER_EVENT = 0, 1, 2


def _is_rate(metric: Metric) -> bool:
    return metric.denominator is not None and metric is not Metric.CPA


def _scale(metric: Metric, events: float | None, point: float) -> tuple[int, float]:
    """(kind, c). A count is its own events. A rate x stands for x * c events, with c the
    expected events over the point. A cost per event x stands for c / x events, with c the
    expected events times the point. Without a size, every value is treated as a count,
    as calibration did before sizes were recorded."""
    if metric.denominator is None or events is None or events <= 0 or point <= 0:
        return _COUNT, 1.0
    if metric is Metric.CPA:
        return _PER_EVENT, events * point
    return _RATE, events / point


def _h(kind, c, x):
    """log(events + 0.5) for the value x: increasing in x for every kind."""
    x = np.maximum(np.asarray(x, dtype=float), 0.0)
    with np.errstate(divide="ignore"):
        per_event = -np.log(c / np.maximum(x, 1e-300) + 0.5)
    return np.where(
        kind == _PER_EVENT, per_event, np.log(np.where(kind == _RATE, c, 1.0) * x + 0.5)
    )


def _inv(kind, c, y):
    y = np.asarray(y, dtype=float)
    with np.errstate(divide="ignore", over="ignore"):
        per_event = c / np.maximum(np.exp(-y) - 0.5, 0.0)  # no events left: unbounded
    return np.where(
        kind == _PER_EVENT, per_event, (np.exp(y) - 0.5) / np.where(kind == _RATE, c, 1.0)
    )


def _sides(kind, c, point, lo, hi):
    """Distance from the point down to lo and up to hi, on the events scale."""
    centre = _h(kind, c, point)
    return (np.maximum(centre - _h(kind, c, lo), 1e-6), np.maximum(_h(kind, c, hi) - centre, 1e-6))


def calibrate(scores: list[Score]) -> Calibration:
    """Fit a bias multiplier and a range multiplier per (analysis, stratum), then a range
    multiplier per (analysis, size band) on top.

    Fitted on raw forecasts, never on corrected ones, so the correction does not chase its
    own output. Every fit is shrunk toward "no change" when few predictions are scored. A
    rate's point is left alone: its bias did not help on Criteo and made GA4's conversion
    rate worse.
    """
    groups: dict[tuple[AnalysisKey, str], list[Score]] = defaultdict(list)
    for s in scores:
        groups[(s.analysis, s.stratum)].append(s)
    by_stratum: dict[tuple[AnalysisKey, str], CalibrationUsed] = {}
    # z over the stratum's own range multiplier, per (analysis, size band)
    residual: dict[tuple[AnalysisKey, str], list[float]] = defaultdict(list)
    level: dict[AnalysisKey, float] = {}
    for key, group in groups.items():
        n = len(group)
        coverage = sum(s.covered_raw for s in group) / n
        if n < MIN_SCORED:
            by_stratum[key] = CalibrationUsed(1.0, 1.0, n, coverage)
            continue
        weight = n / (n + SHRINK)
        scale = [_scale(s.metric, s.events, s.raw.point) for s in group]
        kind = np.array([k for k, _ in scale])
        c = np.array([v for _, v in scale])
        actual = np.array([s.actual for s in group])
        point, lo, hi = (
            np.array([getattr(s.raw, f) for s in group]) for f in ("point", "lo", "hi")
        )
        r = _h(kind, c, actual) - _h(kind, c, point)
        bias = 1.0 if _is_rate(group[0].metric) else math.exp(float(r.mean()) * weight)
        down, up = _sides(kind, c, point, lo, hi)
        gap = _h(kind, c, actual) - _h(kind, c, bias * point)
        z = np.where(gap >= 0, gap / up, -gap / down)
        level[key[0]] = group[0].raw.level
        widen = max(1.0 + (float(np.quantile(z, level[key[0]])) - 1.0) * weight, 0.05)
        by_stratum[key] = CalibrationUsed(bias, widen, n, coverage)
        for s, zi in zip(group, z, strict=True):
            if s.events is not None:
                residual[(key[0], size_band(s.events))].append(float(zi) / widen)
    by_size = {}
    for key, ratios in residual.items():
        n = len(ratios)
        if n >= MIN_SCORED:
            q = float(np.quantile(ratios, level[key[0]]))
            by_size[key] = 1.0 + (q - 1.0) * n / (n + SHRINK)
    return Calibration(by_stratum, by_size)


def _floor(finding: Finding) -> float:
    """The count the outcome already holds, which no correction may go below.

    Only a count whose target overlaps the days already observed has one: a day still
    collecting late conversions has at least what was seen. A forecast of a later window
    (change detection's next week) has none, even though its naive baseline is a count:
    this week's count is no floor on next week's. A rate has none either.
    """
    c = finding.commitment
    if c is None or finding.metric.denominator is not None:
        return 0.0
    if c.target.date_from > finding.evidence.date_to:
        return 0.0
    return c.baselines["naive"]


def correct(finding: Finding, used: CalibrationUsed) -> Interval:
    """point * bias, and the interval re-centred on it with each side's distance on the
    events scale scaled by widen, never below the count the outcome already holds
    (`_floor`)."""
    raw = finding.value
    if used.bias == 1.0 and used.widen == 1.0:
        return raw
    c = finding.commitment
    kind, k = _scale(finding.metric, c.events if c else None, raw.point)
    floor = _floor(finding)
    down, up = _sides(kind, k, raw.point, raw.lo, raw.hi)
    centre = _h(kind, k, raw.point * used.bias)
    point = max(raw.point * used.bias, floor)
    lo = max(float(_inv(kind, k, centre - down * used.widen)), floor)
    hi = float(_inv(kind, k, centre + up * used.widen))
    return Interval(point, min(lo, point), max(hi, point), raw.level)


def scorecard(
    scores: list[Score], *, by: Literal["stratum", "size"] = "stratum"
) -> list[ScorecardRow]:
    """Coverage against nominal, and median error for corrected, raw and each baseline,
    per (analysis, stratum), or per (analysis, size band) with the band in `stratum`."""
    groups: dict[tuple[AnalysisKey, str], list[Score]] = defaultdict(list)
    for s in scores:
        groups[(s.analysis, s.stratum if by == "stratum" else size_band(s.events))].append(s)
    rows = []
    order = sorted(groups, key=lambda k: (str(k[0]), _stratum_order(k[1])))
    for analysis, stratum in order:
        group = groups[(analysis, stratum)]
        names = sorted(set.intersection(*(set(s.baselines) for s in group)))
        rows.append(
            ScorecardRow(
                analysis=analysis,
                stratum=stratum,
                n=len(group),
                nominal=group[0].raw.level,
                coverage=float(np.mean([s.covered for s in group])),
                coverage_raw=float(np.mean([s.covered_raw for s in group])),
                median_ape_corrected=float(np.median([s.ape("corrected") for s in group])),
                median_ape_raw=float(np.median([s.ape("raw") for s in group])),
                median_ape_baselines={
                    b: float(np.median([s.ape(b) for s in group])) for b in names
                },
                weighted_ape={
                    w: sum(abs(s.forecast(w) - s.actual) for s in group)
                    / max(sum(s.actual for s in group), 1.0)
                    for w in ("corrected", "raw", *names)
                },
                actual_sum=float(sum(s.actual for s in group)),
                forecast_sum={
                    w: float(sum(s.forecast(w) for s in group))
                    for w in ("corrected", "raw", *names)
                },
            )
        )
    return rows


def _stratum_order(stratum: str) -> tuple[int, str]:
    if stratum in SIZE_BANDS:
        return (SIZE_BANDS.index(stratum), stratum)
    digits = "".join(ch for ch in stratum if ch.isdigit())
    return (int(digits) if digits else -1, stratum)
