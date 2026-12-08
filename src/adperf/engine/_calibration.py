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


@dataclass(frozen=True)
class ScoreTable:
    analysis: np.ndarray
    stratum: np.ndarray
    size: np.ndarray
    metric: np.ndarray
    events: np.ndarray
    has_events: np.ndarray
    actual: np.ndarray
    level: np.ndarray
    raw_point: np.ndarray
    raw_lo: np.ndarray
    raw_hi: np.ndarray
    point: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    baselines: dict[str, np.ndarray]


MIN_SCORED = 20
SHRINK = 30.0
NEWEST_STRATUM = "age=0d"
NEWEST_SHRINK = 300.0
PSEUDO_TOTAL = 1.0
SIZE_EDGES = (1.0, 5.0, 25.0, 100.0, 1000.0)
SIZE_BANDS = ("<1", "1-5", "5-25", "25-100", "100-1000", "1000+")
UNKNOWN_SIZE = "unsized"


def size_band(events: float | None) -> str:
    return UNKNOWN_SIZE if events is None else SIZE_BANDS[bisect_right(SIZE_EDGES, events)]


@dataclass(frozen=True)
class Calibration:
    by_stratum: dict[tuple[AnalysisKey, str], CalibrationUsed]
    by_size: dict[tuple[AnalysisKey, str], float] = field(default_factory=dict)
    by_newest: dict[tuple[AnalysisKey, str, str], float] = field(default_factory=dict)

    def for_(self, analysis: AnalysisKey, stratum: str, events: float | None) -> CalibrationUsed:
        used = self.by_stratum.get((analysis, stratum), IDENTITY)
        band = size_band(events)
        factor = self.by_newest.get(
            (analysis, stratum, band), self.by_size.get((analysis, band), 1.0)
        )
        stratum_is_corrected = used.n_scored >= MIN_SCORED
        if not stratum_is_corrected:
            return used
        return replace(used, widen=max(used.widen * factor, 0.05))


_COUNT, _RATE, _PER_EVENT = 0, 1, 2
_COUNT_METRICS = [m.name for m in Metric if m.is_count]


def _is_rate(metric: Metric) -> bool:
    return metric.denominator is not None and metric is not Metric.CPA


def _scale(metric: Metric, events: float | None, point: float) -> tuple[int, float]:
    if metric.denominator is None or events is None or events <= 0 or point <= 0:
        return _COUNT, 1.0
    if metric is Metric.CPA:
        return _PER_EVENT, events * point
    return _RATE, events / point


def _h(kind, c, x):
    x = np.maximum(np.asarray(x, dtype=float), 0.0)
    with np.errstate(divide="ignore"):
        per_event = -np.log(c / np.maximum(x, 1e-300) + 0.5)
    return np.where(
        kind == _PER_EVENT, per_event, np.log(np.where(kind == _RATE, c, 1.0) * x + 0.5)
    )


def _inv(kind, c, y):
    y = np.asarray(y, dtype=float)
    with np.errstate(divide="ignore", over="ignore"):
        per_event = c / np.maximum(np.exp(-y) - 0.5, 0.0)
    return np.where(
        kind == _PER_EVENT, per_event, (np.exp(y) - 0.5) / np.where(kind == _RATE, c, 1.0)
    )


def _sides(kind, c, point, lo, hi):
    centre = _h(kind, c, point)
    return (np.maximum(centre - _h(kind, c, lo), 1e-6), np.maximum(_h(kind, c, hi) - centre, 1e-6))


def _total_ratio(observed: np.ndarray, point: np.ndarray, weight: float) -> float:
    ratio = (float(observed.sum()) + PSEUDO_TOTAL) / (float(point.sum()) + PSEUDO_TOTAL)
    return math.exp(math.log(ratio) * weight)


def _scale_columns(table: ScoreTable) -> tuple[np.ndarray, np.ndarray]:
    plain = (
        np.isin(table.metric, _COUNT_METRICS)
        | ~table.has_events
        | (table.events <= 0)
        | (table.raw_point <= 0)
    )
    per_event = table.metric == Metric.CPA.name
    with np.errstate(all="ignore"):
        scale = np.where(
            plain,
            1.0,
            np.where(per_event, table.events * table.raw_point, table.events / table.raw_point),
        )
    kind = np.where(plain, _COUNT, np.where(per_event, _PER_EVENT, _RATE))
    return kind, scale


def _grouped(analysis: np.ndarray, labels: np.ndarray) -> dict[tuple[AnalysisKey, str], np.ndarray]:
    import pandas as pd

    analysis_codes, analyses = pd.factorize(analysis)
    label_codes, label_names = pd.factorize(labels)
    combined = analysis_codes.astype(np.int64) * len(label_names) + label_codes
    order = np.argsort(combined, kind="stable")
    sorted_codes = combined[order]
    cuts = np.flatnonzero(np.diff(sorted_codes)) + 1
    found = [
        (
            (
                AnalysisKey.parse(str(analyses[int(c) // len(label_names)])),
                str(label_names[int(c) % len(label_names)]),
            ),
            idx,
        )
        for c, idx in zip(sorted_codes[np.r_[0, cuts]], np.split(order, cuts), strict=True)
    ]
    return dict(sorted(found, key=lambda item: int(item[1][0])))


def calibrate(table: ScoreTable) -> Calibration:
    if len(table.actual) == 0:
        return Calibration({})
    kind, scale = _scale_columns(table)
    raw_covered = _covers(table.raw_lo, table.raw_hi, table.actual)
    by_stratum: dict[tuple[AnalysisKey, str], CalibrationUsed] = {}
    residual: dict[tuple[AnalysisKey, str], list[np.ndarray]] = defaultdict(list)
    newest: dict[tuple[AnalysisKey, str, str], list[np.ndarray]] = defaultdict(list)
    level: dict[AnalysisKey, float] = {}
    for key, idx in _grouped(table.analysis, table.stratum).items():
        n = len(idx)
        coverage = int(np.count_nonzero(raw_covered[idx])) / n
        if n < MIN_SCORED:
            by_stratum[key] = CalibrationUsed(1.0, 1.0, n, coverage)
            continue
        weight = n / (n + SHRINK)
        metric = Metric[str(table.metric[idx[0]])]
        c = scale[idx]
        group_kind = kind[idx]
        point, lo, hi = table.raw_point[idx], table.raw_lo[idx], table.raw_hi[idx]
        observed = table.actual[idx]
        bias = 1.0 if _is_rate(metric) else _total_ratio(observed, point, weight)
        down, up = _sides(group_kind, c, point, lo, hi)
        actual = _cell_edge(metric, observed, bias * point)
        gap = _h(group_kind, c, actual) - _h(group_kind, c, bias * point)
        z = np.where(gap >= 0, gap / up, -gap / down)
        level[key[0]] = float(table.level[idx[0]])
        widen = max(1.0 + (float(np.quantile(z, level[key[0]])) - 1.0) * weight, 0.05)
        by_stratum[key] = CalibrationUsed(bias, widen, n, coverage)
        sized = table.has_events[idx]
        ratio = z[sized] / widen
        band = np.searchsorted(SIZE_EDGES, table.events[idx][sized], side="right")
        for b in np.unique(band):
            part = ratio[band == b]
            residual[(key[0], SIZE_BANDS[b])].append(part)
            if key[1] == NEWEST_STRATUM:
                newest[(key[0], key[1], SIZE_BANDS[b])].append(part)
    by_size = {}
    for key, parts in residual.items():
        ratios = np.concatenate(parts)
        n = len(ratios)
        if n >= MIN_SCORED:
            q = float(np.quantile(ratios, level[key[0]]))
            by_size[key] = 1.0 + (q - 1.0) * n / (n + SHRINK)
    by_newest = {}
    for (analysis, stratum, band_name), parts in newest.items():
        ratios = np.concatenate(parts)
        n = len(ratios)
        pooled = by_size.get((analysis, band_name), 1.0)
        q = float(np.quantile(ratios, level[analysis]))
        by_newest[(analysis, stratum, band_name)] = pooled + (q - pooled) * n / (n + NEWEST_SHRINK)
    return Calibration(by_stratum, by_size, by_newest)


def _floor(finding: Finding) -> float:
    c = finding.commitment
    if c is None or finding.metric.denominator is not None:
        return 0.0
    if c.target.date_from > finding.evidence.date_to:
        return 0.0
    return c.baselines["naive"]


def correct(finding: Finding, used: CalibrationUsed) -> Interval:
    raw = finding.value.whole() if finding.metric.is_count else finding.value
    if raw.lo == raw.point == raw.hi or (used.bias == 1.0 and used.widen == 1.0):
        return raw
    c = finding.commitment
    kind, k = _scale(finding.metric, c.events if c else None, raw.point)
    floor = _floor(finding)
    down, up = _sides(kind, k, raw.point, raw.lo, raw.hi)
    centre = _h(kind, k, raw.point * used.bias)
    point = max(raw.point * used.bias, floor)
    lo = max(float(_inv(kind, k, centre - down * used.widen)), floor)
    hi = float(_inv(kind, k, centre + up * used.widen))
    out = Interval(point, min(lo, point), max(hi, point), raw.level)
    return out.whole() if finding.metric.is_count else out


def _cell_edge(metric: Metric, actual: np.ndarray, point: np.ndarray) -> np.ndarray:
    if not metric.is_count:
        return actual
    nearer = np.where(actual < point, np.minimum(actual + 1.0, point), actual)
    return np.where(actual > point, np.maximum(actual - 1.0, point), nearer)


def scorecard(
    scores: list[Score], *, by: Literal["stratum", "size"] = "stratum"
) -> list[ScorecardRow]:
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


def _close(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    with np.errstate(all="ignore"):
        diff = np.abs(a - b)
        near = (diff <= 1e-9 * np.abs(b)) | (diff <= 1e-9 * np.abs(a))
        return (a == b) | (np.isfinite(a) & np.isfinite(b) & near)


def _covers(lo: np.ndarray, hi: np.ndarray, x: np.ndarray) -> np.ndarray:
    return ((lo <= x) & (x <= hi)) | _close(x, lo) | _close(x, hi)


def scorecard_table(
    table: ScoreTable, *, by: Literal["stratum", "size"] = "stratum"
) -> list[ScorecardRow]:
    labels = table.stratum if by == "stratum" else table.size
    if len(labels) == 0:
        return []
    groups = _grouped(table.analysis, labels)
    actual = table.actual
    scale = np.maximum(actual, 1.0)
    covered = _covers(table.lo, table.hi, actual)
    raw_covered = _covers(table.raw_lo, table.raw_hi, actual)
    forecasts = {"corrected": table.point, "raw": table.raw_point, **table.baselines}
    apes = {w: np.abs(f - actual) / scale for w, f in forecasts.items()}
    rows = []
    for analysis, stratum in sorted(groups, key=lambda k: (str(k[0]), _stratum_order(k[1]))):
        idx = groups[(analysis, stratum)]
        names = sorted(n for n, v in table.baselines.items() if not np.isnan(v[idx]).any())
        total = actual[idx].tolist()
        rows.append(
            ScorecardRow(
                analysis=analysis,
                stratum=stratum,
                n=len(idx),
                nominal=float(table.level[idx[0]]),
                coverage=float(np.mean(covered[idx])),
                coverage_raw=float(np.mean(raw_covered[idx])),
                median_ape_corrected=float(np.median(apes["corrected"][idx])),
                median_ape_raw=float(np.median(apes["raw"][idx])),
                median_ape_baselines={b: float(np.median(apes[b][idx])) for b in names},
                weighted_ape={
                    w: sum(np.abs(forecasts[w][idx] - actual[idx]).tolist()) / max(sum(total), 1.0)
                    for w in ("corrected", "raw", *names)
                },
                actual_sum=float(sum(total)),
                forecast_sum={
                    w: float(sum(forecasts[w][idx].tolist())) for w in ("corrected", "raw", *names)
                },
            )
        )
    return rows


def _stratum_order(stratum: str) -> tuple[int, str]:
    if stratum in SIZE_BANDS:
        return (SIZE_BANDS.index(stratum), stratum)
    digits = "".join(ch for ch in stratum if ch.isdigit())
    return (int(digits) if digits else -1, stratum)
