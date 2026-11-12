"""Self-correction: what past scores say about the next answer. Pure.

Calibration is not stored state. It is a function of the scores observable before the run
date, recomputed on every run, and the values used are stamped on each estimate row.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from ._types import (
    IDENTITY,
    AnalysisKey,
    CalibrationUsed,
    Finding,
    Interval,
    Score,
    ScorecardRow,
)


@dataclass(frozen=True)
class Calibration:
    """Correction per (analysis, stratum). A missing key means IDENTITY."""

    by_stratum: dict[tuple[AnalysisKey, str], CalibrationUsed]

    def for_(self, analysis: AnalysisKey, stratum: str) -> CalibrationUsed:
        return self.by_stratum.get((analysis, stratum), IDENTITY)


def _log(x: float) -> float:
    return math.log(max(x, 0.0) + 0.5)


def _sides(iv: Interval) -> tuple[float, float]:
    """Log distance from the point down to lo and up to hi."""
    centre = _log(iv.point)
    return max(centre - _log(iv.lo), 1e-6), max(_log(iv.hi) - centre, 1e-6)


def _z(actual: float, centre: float, iv: Interval) -> float:
    """How many of the interval's own half-widths the actual sits from the centre."""
    down, up = _sides(iv)
    gap = _log(actual) - centre
    return gap / up if gap >= 0 else -gap / down


def calibrate(scores: list[Score], *, min_scored: int = 20, shrink: float = 30.0) -> Calibration:
    """Fit a bias multiplier and an interval widening per (analysis, stratum).

    Fitted on raw forecasts, never on corrected ones, so the correction does not chase its
    own output. Both are shrunk toward "no change" when few predictions are scored.
    """
    groups: dict[tuple[AnalysisKey, str], list[Score]] = defaultdict(list)
    for s in scores:
        groups[(s.analysis, s.stratum)].append(s)
    out: dict[tuple[AnalysisKey, str], CalibrationUsed] = {}
    for key, group in groups.items():
        n = len(group)
        coverage = sum(s.covered_raw for s in group) / n
        if n < min_scored:
            out[key] = CalibrationUsed(1.0, 1.0, n, coverage)
            continue
        weight = n / (n + shrink)
        r = np.array([_log(s.actual) - _log(s.raw.point) for s in group])
        bias = math.exp(float(r.mean()) * weight)
        z = np.array([_z(s.actual, _log(bias * s.raw.point), s.raw) for s in group])
        level = group[0].raw.level
        widen = 1.0 + (float(np.quantile(z, level)) - 1.0) * weight
        out[key] = CalibrationUsed(bias, max(widen, 0.05), n, coverage)
    return Calibration(out)


def correct(finding: Finding, used: CalibrationUsed) -> Interval:
    """point * bias, and the interval re-centred on it with its log-width scaled by widen.
    A count is never put below the naive count already seen; a rate has no such floor."""
    raw = finding.value
    if used.bias == 1.0 and used.widen == 1.0:
        return raw
    is_count = finding.commitment and finding.metric.denominator is None
    floor = finding.commitment.baselines["naive"] if is_count else 0.0
    down, up = _sides(raw)
    centre = _log(raw.point * used.bias)
    point = max(raw.point * used.bias, floor)
    lo = math.exp(centre - down * used.widen) - 0.5
    hi = math.exp(centre + up * used.widen) - 0.5
    return Interval(point, min(max(lo, floor), point), max(hi, point), raw.level)


def scorecard(scores: list[Score]) -> list[ScorecardRow]:
    """Coverage against nominal, and median error for corrected, raw and each baseline,
    per (analysis, stratum)."""
    groups: dict[tuple[AnalysisKey, str], list[Score]] = defaultdict(list)
    for s in scores:
        groups[(s.analysis, s.stratum)].append(s)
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
                forecast_sum={w: float(sum(s.forecast(w) for s in group))
                              for w in ("corrected", "raw", *names)},
            )
        )
    return rows


def _stratum_order(stratum: str) -> tuple[int, str]:
    digits = "".join(ch for ch in stratum if ch.isdigit())
    return (int(digits) if digits else -1, stratum)
