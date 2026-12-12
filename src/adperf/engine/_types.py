from __future__ import annotations

import enum
import hashlib
import json
import math
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from functools import cached_property
from typing import Literal, NamedTuple, NewType

Dimension = NewType("Dimension", str)


class DimensionKind(enum.Enum):
    CONTEXT = "context"
    TIME = "time"
    AUDIENCE = "audience"
    GEO = "geo"


DIMENSIONS: dict[Dimension, DimensionKind] = {
    Dimension("device"): DimensionKind.CONTEXT,
    Dimension("os"): DimensionKind.CONTEXT,
    Dimension("publisher_platform"): DimensionKind.CONTEXT,
    Dimension("placement"): DimensionKind.CONTEXT,
    Dimension("network"): DimensionKind.CONTEXT,
    Dimension("site"): DimensionKind.CONTEXT,
    Dimension("hour"): DimensionKind.TIME,
    Dimension("day_of_week"): DimensionKind.TIME,
    Dimension("age"): DimensionKind.AUDIENCE,
    Dimension("gender"): DimensionKind.AUDIENCE,
    Dimension("country"): DimensionKind.GEO,
    Dimension("region"): DimensionKind.GEO,
}


def dimension(name: str) -> Dimension:
    name = name.strip().casefold()
    if name in DIMENSIONS or (name.startswith("x_") and len(name) > 2):
        return Dimension(name)
    known = ", ".join(sorted(DIMENSIONS))
    raise ValueError(f"unknown dimension {name!r}; use one of {known}, or an x_ name")


@dataclass(frozen=True, order=True)
class Breakdown:
    dims: tuple[Dimension, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "dims", tuple(sorted({dimension(d) for d in self.dims})))

    @property
    def key(self) -> str:
        return "+".join(self.dims)

    @classmethod
    def parse(cls, key: str) -> Breakdown:
        return cls(tuple(Dimension(d) for d in key.split("+") if d))


TOTAL = Breakdown(())


def _escape(value: str) -> str:
    return value.replace("%", "%25").replace("|", "%7C")


@dataclass(frozen=True, order=True)
class Segment:
    breakdown: Breakdown
    values: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return "|".join(_escape(v) for v in self.values)

    @classmethod
    def parse(cls, breakdown: Breakdown, key: str) -> Segment:
        if not breakdown.dims:
            return cls(breakdown, ())
        parts = key.split("|")
        return cls(breakdown, tuple(p.replace("%7C", "|").replace("%25", "%") for p in parts))

    def label(self) -> str:
        if not self.values:
            return "overall"
        return ", ".join(f"{d} {v}" for d, v in zip(self.breakdown.dims, self.values, strict=True))


EntityLevel = Literal["campaign", "ad"]


@dataclass(frozen=True, order=True)
class Entity:
    platform: str
    account_key: str
    level: EntityLevel
    key: str
    name: str = field(default="", compare=False)

    def label(self) -> str:
        return self.name or self.key


class Metric(enum.Enum):
    CONVERSIONS = ("conversions", None)
    CLICKS = ("clicks", None)
    CTR = ("clicks", "impressions")
    CVR = ("conversions", "clicks")
    CPA = ("spend", "conversions")

    @property
    def numerator(self) -> str:
        return self.value[0]

    @property
    def denominator(self) -> str | None:
        return self.value[1]

    @property
    def is_count(self) -> bool:
        return self.denominator is None

    @property
    def lower_is_better(self) -> bool:
        return self is Metric.CPA

    @property
    def words(self) -> str:
        return {"CTR": "click rate", "CVR": "conversion rate", "CPA": "cost per conversion"}.get(
            self.name, self.value[0]
        )


@dataclass(frozen=True)
class Subject:
    entity: Entity
    segment: Segment


@dataclass(frozen=True)
class Interval:
    point: float
    lo: float
    hi: float
    level: float = 0.8

    def whole(self) -> Interval:
        lo = float(math.floor(self.lo + 1e-9))
        hi = float(math.ceil(self.hi - 1e-9))
        return Interval(self.point, min(lo, self.point), max(hi, self.point), self.level)

    def contains(self, x: float) -> bool:
        return (
            self.lo <= x <= self.hi
            or math.isclose(x, self.lo, rel_tol=1e-9)
            or math.isclose(x, self.hi, rel_tol=1e-9)
        )


class Verdict(enum.Enum):
    LOWER = "lower"
    HIGHER = "higher"
    NOT_DISTINGUISHABLE = "not_distinguishable"

    @classmethod
    def compare(cls, a: Interval, b: Interval) -> Verdict:
        if a.lo > b.hi:
            return cls.HIGHER
        if a.hi < b.lo:
            return cls.LOWER
        return cls.NOT_DISTINGUISHABLE


class Flag(enum.Enum):
    THIN = "thin"
    IMMATURE = "immature"
    UNCALIBRATED = "uncalibrated"
    NO_OWN_CURVE = "no_own_curve"
    NO_SEASON_PRECEDENT = "no_season_precedent"
    FINAL = "final"


@dataclass(frozen=True)
class Step:
    code: str
    values: dict[str, float | int | str]


NO_UPLOADS_TEXT = "Nothing has been uploaded yet. Upload an export to begin."
ALL_RETRACTED_TEXT = (
    "Every upload has been retracted. Upload an export, or the same file again to restore it."
)


class Reason(enum.Enum):
    NO_CUT = "no_cut"
    MISSING_COLUMN = "missing_column"
    NEEDS_SEGMENT = "needs_segment"
    TOO_FEW_SEGMENTS = "too_few_segments"
    TOO_FEW_EVENTS = "too_few_events"
    TOO_FEW_DAYS = "too_few_days"
    SINGLE_UPLOAD = "single_upload"
    NEEDS_RESTATED_HISTORY = "needs_restated_history"
    METRIC_SUBSTITUTED = "metric_substituted"
    NO_UPLOADS = "no_uploads"
    ALL_RETRACTED = "all_retracted"


@dataclass(frozen=True)
class Unmet:
    code: Reason
    values: dict[str, float | int | str] = field(default_factory=dict, hash=False)


@dataclass(frozen=True)
class Evidence:
    rows: int
    events: float
    date_from: date
    date_to: date
    upload_ids: tuple[str, ...]
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class Target:
    date_from: date
    date_to: date
    resolves_on: date


@dataclass(frozen=True)
class Commitment:
    target: Target
    baselines: dict[str, float]
    stratum: str
    events: float | None

    def __post_init__(self) -> None:
        if "naive" not in self.baselines:
            raise ValueError("a prediction needs a naive baseline")


@dataclass(frozen=True)
class AnalysisKey:
    name: str
    version: int
    params: str = ""

    def __str__(self) -> str:
        return f"{self.name}@{self.version}" + (f"[{self.params}]" if self.params else "")

    @classmethod
    def parse(cls, text: str) -> AnalysisKey:
        name, _, rest = text.partition("@")
        version, _, params = rest.partition("[")
        return cls(name, int(version), params.rstrip("]"))


@dataclass(frozen=True)
class Finding:
    subject: Subject
    metric: Metric
    value: Interval
    evidence: Evidence
    flags: frozenset[Flag] = frozenset()
    commitment: Commitment | None = None
    rank: int | None = None


@dataclass(frozen=True)
class CalibrationUsed:
    bias: float
    widen: float
    n_scored: int
    coverage_before: float | None


IDENTITY = CalibrationUsed(1.0, 1.0, 0, None)


def _digest(*parts: object) -> str:
    text = json.dumps(parts, default=str, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Estimate:
    analysis: AnalysisKey
    as_of: date
    snapshot_id: str
    finding: Finding
    value: Interval
    calibration: CalibrationUsed

    @cached_property
    def estimate_key(self) -> str:
        s, c = self.finding.subject, self.finding.commitment
        window = (c.target.date_from, c.target.date_to) if c else None
        return _digest(
            str(self.analysis),
            s.entity.platform,
            s.entity.account_key,
            s.entity.level,
            s.entity.key,
            s.segment.breakdown.key,
            s.segment.key,
            self.finding.metric.name,
            window,
            self.as_of,
        )

    @cached_property
    def estimate_id(self) -> str:
        cal = self.calibration
        return _digest(
            self.estimate_key,
            self.snapshot_id,
            round(cal.bias, 9),
            round(cal.widen, 9),
            cal.n_scored,
        )

    @property
    def is_prediction(self) -> bool:
        return self.finding.commitment is not None


@dataclass(frozen=True)
class Score:
    estimate_id: str
    analysis: AnalysisKey
    stratum: str
    as_of: date
    resolved_on: date
    actual: float
    raw: Interval
    corrected: Interval
    baselines: dict[str, float]
    metric: Metric
    events: float | None

    @property
    def covered(self) -> bool:
        return self.corrected.contains(self.actual)

    @property
    def covered_raw(self) -> bool:
        return self.raw.contains(self.actual)

    def forecast(self, which: str) -> float:
        if which == "raw":
            return self.raw.point
        if which == "corrected":
            return self.corrected.point
        return self.baselines[which]

    def ape(self, which: str) -> float:
        return abs(self.forecast(which) - self.actual) / max(self.actual, 1.0)


@dataclass(frozen=True)
class ScorecardRow:
    analysis: AnalysisKey
    stratum: str
    n: int
    nominal: float
    coverage: float
    coverage_raw: float
    median_ape_corrected: float
    median_ape_raw: float
    median_ape_baselines: dict[str, float]
    weighted_ape: dict[str, float] = field(default_factory=dict)
    actual_sum: float = 0.0
    forecast_sum: dict[str, float] = field(default_factory=dict)


class Severity(enum.Enum):
    BLOCK = "block"
    WARN = "warn"
    INFO = "info"


class IssueCode(enum.Enum):
    UNMAPPED_BREAKDOWN = "unmapped_breakdown"
    UNPARSED_NUMBERS = "unparsed_numbers"
    UNKNOWN_HEADERS = "unknown_headers"
    DROPPED_ROWS = "dropped_rows"
    IMPOSSIBLE_COUNTS = "impossible_counts"
    DATE_GAPS = "date_gaps"
    MIXED_CURRENCY = "mixed_currency"
    CUT_MISMATCH = "cut_mismatch"
    RESTATED_DOWN = "restated_down"
    BACKFILL_DRIFT = "backfill_drift"
    MEASURE_LOST = "measure_lost"
    NEGATIVE_SPEND = "negative_spend"
    FUTURE_ROWS = "future_rows"
    OVERLAPS_UPLOAD = "overlaps_upload"


class PreviewLevel(enum.Enum):
    OK = "ok"
    WARN = "warn"
    BLOCK = "block"


class Policy(NamedTuple):
    severity: Severity
    overridable: bool = False


POLICY: Mapping[IssueCode, Policy] = {
    IssueCode.UNMAPPED_BREAKDOWN: Policy(Severity.BLOCK),
    IssueCode.UNPARSED_NUMBERS: Policy(Severity.WARN),
    IssueCode.UNKNOWN_HEADERS: Policy(Severity.INFO),
    IssueCode.DROPPED_ROWS: Policy(Severity.INFO),
    IssueCode.IMPOSSIBLE_COUNTS: Policy(Severity.WARN),
    IssueCode.DATE_GAPS: Policy(Severity.WARN),
    IssueCode.MIXED_CURRENCY: Policy(Severity.BLOCK, overridable=True),
    IssueCode.CUT_MISMATCH: Policy(Severity.WARN),
    IssueCode.RESTATED_DOWN: Policy(Severity.WARN),
    IssueCode.BACKFILL_DRIFT: Policy(Severity.WARN),
    IssueCode.MEASURE_LOST: Policy(Severity.BLOCK, overridable=True),
    IssueCode.NEGATIVE_SPEND: Policy(Severity.BLOCK, overridable=True),
    IssueCode.FUTURE_ROWS: Policy(Severity.BLOCK),
    IssueCode.OVERLAPS_UPLOAD: Policy(Severity.WARN),
}

_LEVEL_OF: Mapping[Severity, PreviewLevel] = {
    Severity.BLOCK: PreviewLevel.BLOCK,
    Severity.WARN: PreviewLevel.WARN,
    Severity.INFO: PreviewLevel.OK,
}
_LEVELS = tuple(PreviewLevel)


@dataclass(frozen=True)
class Issue:
    code: IssueCode
    severity: Severity
    count: int
    detail: str
    overridable: bool = False
    accepted: bool = False

    @classmethod
    def of(cls, code: IssueCode, count: int, detail: str) -> Issue:
        policy = POLICY[code]
        return cls(code, policy.severity, count, detail, policy.overridable)


def level_of(issues: Iterable[Issue]) -> PreviewLevel:
    worst = max((_LEVELS.index(_LEVEL_OF[i.severity]) for i in issues), default=0)
    return _LEVELS[worst]


@dataclass(frozen=True)
class QualityReport:
    issues: tuple[Issue, ...] = ()

    @property
    def level(self) -> PreviewLevel:
        return level_of(self.issues)

    def blocking(self, accepted: Collection[IssueCode] = ()) -> tuple[Issue, ...]:
        return tuple(
            i
            for i in self.issues
            if i.severity is Severity.BLOCK and not (i.overridable and i.code in accepted)
        )

    def to_json(self) -> str:
        return json.dumps(
            [
                {
                    "code": i.code.value,
                    "severity": i.severity.value,
                    "count": i.count,
                    "detail": i.detail,
                    "overridable": i.overridable,
                    "accepted": i.accepted,
                }
                for i in self.issues
            ]
        )

    @classmethod
    def from_json(cls, text: str) -> QualityReport:
        return cls(
            tuple(
                Issue(
                    IssueCode(d["code"]),
                    Severity(d["severity"]),
                    d["count"],
                    d["detail"],
                    d.get("overridable", False),
                    d.get("accepted", False),
                )
                for d in json.loads(text)
            )
        )


@dataclass(frozen=True)
class Recommendation:
    recommendation_id: str
    action: str
    basis: tuple[str, ...]
    verdict: Literal["pending", "approved", "rejected"] = "pending"


DecisionOutcome = Literal["recorded", "already_recorded"]


@dataclass(frozen=True)
class Decision:
    recommendation: Recommendation
    outcome: DecisionOutcome
