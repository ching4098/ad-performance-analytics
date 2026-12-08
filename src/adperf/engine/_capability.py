from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import NormalDist
from typing import TYPE_CHECKING, Protocol

import numpy as np

from ._ledger import MEASURES, Snapshot
from ._types import AnalysisKey, Breakdown, EntityLevel, Finding, Reason, Unmet

if TYPE_CHECKING:
    import pandas as pd

Z80 = NormalDist().inv_cdf(0.9)


@dataclass(frozen=True)
class CutProfile:
    breakdown: Breakdown
    level: EntityLevel
    entities: int
    segments: int
    days: int
    present: frozenset[str]
    clicks: float
    conversions: float
    median_events_per_cell: float


@dataclass(frozen=True)
class DataProfile:
    as_of: date
    snapshot_id: str
    date_min: date | None
    date_max: date | None
    cuts: tuple[CutProfile, ...]
    restated_conversions_by_age: dict[int, float]
    max_restated_age: int
    currencies: frozenset[str]

    def cut(self, breakdown: Breakdown) -> CutProfile | None:
        return next((c for c in self.cuts if c.breakdown == breakdown), None)


def profile(snap: Snapshot) -> DataProfile:
    stats = snap.cut_stats()
    cuts = tuple(
        CutProfile(
            breakdown=Breakdown.parse(r.breakdown),
            level="ad" if r.has_ads else "campaign",
            entities=int(r.ads if r.has_ads else r.campaigns),
            segments=int(r.segments),
            days=int(r.days),
            present=frozenset(m for m in MEASURES if getattr(r, f"n_{m}") > 0),
            clicks=float(r.clicks),
            conversions=float(r.conversions),
            median_events_per_cell=float(r.median_events),
        )
        for r in stats.itertuples()
    )
    hist = snap.restatements("campaign", max_age_days=60)
    by_age: dict[int, float] = {}
    if not hist.empty:
        versions = hist.groupby(["platform", "account_key", "entity_key", "date"])["age_days"]
        restated = hist[versions.transform("count") > 1]
        by_age = {
            int(a): float(v) for a, v in restated.groupby("age_days")["conversions"].sum().items()
        }
    return DataProfile(
        as_of=snap.as_of,
        snapshot_id=snap.snapshot_id,
        date_min=min(stats["date_min"]).date() if len(stats) else None,
        date_max=max(stats["date_max"]).date() if len(stats) else None,
        cuts=cuts,
        restated_conversions_by_age=by_age,
        max_restated_age=max(by_age, default=0),
        currencies=frozenset(
            c for cs in stats["currencies"] if isinstance(cs, list | np.ndarray) for c in cs
        ),
    )


@dataclass(frozen=True)
class Scope:
    breakdown: Breakdown
    level: EntityLevel


@dataclass(frozen=True)
class Requirement:
    name: str
    check: Callable[[DataProfile, Scope], Unmet | None]


def _missing_cut(scope: Scope) -> Unmet:
    return Unmet(Reason.NO_CUT, {"breakdown": scope.breakdown.key})


def has(*columns: str) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        missing = [c for c in columns if c not in cut.present]
        if not missing:
            return None
        return Unmet(
            Reason.MISSING_COLUMN,
            {"columns": ", ".join(missing), "breakdown": scope.breakdown.key},
        )

    return Requirement(f"has({', '.join(columns)})", check)


def segmented() -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        return None if scope.breakdown.dims else Unmet(Reason.NEEDS_SEGMENT)

    return Requirement("segmented", check)


def min_segments(n: int) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        if cut.segments >= n:
            return None
        return Unmet(Reason.TOO_FEW_SEGMENTS, {"have": cut.segments, "need": n})

    return Requirement(f"min_segments({n})", check)


def min_events(column: str, n: float) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        cut = prof.cut(scope.breakdown)
        if cut is None:
            return _missing_cut(scope)
        if column not in cut.present:
            return None
        have = cut.conversions if column == "conversions" else cut.clicks
        if have >= n:
            return None
        return Unmet(Reason.TOO_FEW_EVENTS, {"column": column, "have": have, "need": n})

    return Requirement(f"min_events({column}, {n:g})", check)


def restated_history(horizon_days: int, min_conversions: float) -> Requirement:
    def check(prof: DataProfile, scope: Scope) -> Unmet | None:
        seen = max(
            (v for a, v in prof.restated_conversions_by_age.items() if a >= horizon_days),
            default=0.0,
        )
        if seen >= min_conversions:
            return None
        after = (prof.date_max + timedelta(days=horizon_days)).isoformat() if prof.date_max else ""
        values: dict[str, float | int | str] = {
            "horizon": horizon_days,
            "min_conversions": min_conversions,
            "after": after,
        }
        code = (
            Reason.NEEDS_RESTATED_HISTORY
            if prof.restated_conversions_by_age
            else Reason.SINGLE_UPLOAD
        )
        return Unmet(code, values)

    return Requirement(f"restated_history({horizon_days}, {min_conversions:g})", check)


class Analysis(Protocol):
    @property
    def title(self) -> str: ...

    @property
    def key(self) -> AnalysisKey: ...

    @property
    def requires(self) -> tuple[Requirement, ...]: ...

    def scopes(self, prof: DataProfile) -> list[Scope]: ...

    def run(self, snap: Snapshot, scope: Scope) -> list[Finding]: ...


@dataclass(frozen=True)
class Capability:
    analysis: Analysis
    scope: Scope
    unmet: tuple[Unmet, ...]

    @property
    def supported(self) -> bool:
        return not self.unmet


def detect(prof: DataProfile, analyses: tuple[Analysis, ...]) -> list[Capability]:
    out = []
    for analysis in analyses:
        for scope in analysis.scopes(prof):
            unmet = tuple(m for r in analysis.requires if (m := r.check(prof, scope)))
            out.append(Capability(analysis, scope, unmet))
    return out


def _upload_ids(lists: pd.Series) -> tuple[str, ...]:
    return tuple(sorted({u for ids in lists for u in ids}))
