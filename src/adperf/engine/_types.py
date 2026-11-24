"""Core vocabulary of the engine. Pure data: no I/O, no DuckDB, no pandas."""

from __future__ import annotations

import enum
import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from typing import Literal, NewType

# --------------------------------------------------------------------------- segments

Dimension = NewType("Dimension", str)


class DimensionKind(enum.Enum):
    CONTEXT = "context"
    TIME = "time"
    AUDIENCE = "audience"
    GEO = "geo"


#: The one list of dimension names. Mapping YAMLs alias headers onto these, and may add
#: file-local ones with an `x_` prefix (Criteo's anonymised `x_cat6`), treated as CONTEXT.
#: `hour` is a dimension, not a grain: the date column stays daily.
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
    """Parse a dimension name; unknown names are refused unless file-local (`x_...`)."""
    name = name.strip().casefold()
    if name in DIMENSIONS or (name.startswith("x_") and len(name) > 2):
        return Dimension(name)
    known = ", ".join(sorted(DIMENSIONS))
    raise ValueError(f"unknown dimension {name!r}; use one of {known}, or an x_ name")


@dataclass(frozen=True, order=True)
class Breakdown:
    """Which dimensions a file's rows are split by. `Breakdown(())` is the total cut.

    `dims` is sorted and unique, so the same split always has the same `key`. Rows of
    different breakdowns are different cuts of the same delivery and are never summed.
    """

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
    """One cell of a breakdown, e.g. device=mobile. Values align with `breakdown.dims`."""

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


# --------------------------------------------------------------------------- entities and metrics

EntityLevel = Literal["campaign", "ad"]


@dataclass(frozen=True, order=True)
class Entity:
    """A campaign or an ad. `key` is coalesce(id, name): names are labels, not identity."""

    platform: str
    account_key: str
    level: EntityLevel
    key: str
    name: str = field(default="", compare=False)

    def label(self) -> str:
        return self.name or self.key


class Metric(enum.Enum):
    """numerator / denominator over summable delivery columns; counts have no denominator."""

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


# --------------------------------------------------------------------------- answers


@dataclass(frozen=True)
class Interval:
    point: float
    lo: float
    hi: float
    level: float = 0.8


class Verdict(enum.Enum):
    """The only input to comparison wording: "better" needs non-overlapping intervals."""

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


@dataclass(frozen=True)
class Step:
    code: str
    values: dict[str, float | int | str]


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
    """The outcome is the Finding's metric over the subject's cells for `date_from..date_to`,
    read from the first upload whose known_at >= `resolves_on`."""

    date_from: date
    date_to: date
    resolves_on: date


@dataclass(frozen=True)
class Commitment:
    """Makes a Finding a prediction: a target, baselines that include "naive", a stratum,
    and its size: the events the outcome is expected to be counted from (conversions for a
    count or a cost per conversion, the numerator's events for a rate). Calibration scales
    a rate's range on that count, and corrects forecasts of each size apart."""

    target: Target
    baselines: dict[str, float]
    stratum: str
    #: None only on forecasts logged before sizes were recorded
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
    """What an analysis returns: the model's own answer, before self-correction."""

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
    """A Finding as the engine answered it on `as_of`. One row of `engine.estimates`.

    estimate_key hashes the question; estimate_id hashes the key, the snapshot and the
    calibration. No wall clock is hashed, so the same inputs give the same id.
    """

    analysis: AnalysisKey
    as_of: date
    snapshot_id: str
    finding: Finding
    value: Interval
    calibration: CalibrationUsed

    @property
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

    @property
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
    """A prediction met its outcome. Derived by `_ledger.scores`, never stored."""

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
    #: Commitment.events; None for forecasts logged before it was recorded
    events: float | None

    @property
    def covered(self) -> bool:
        return self.corrected.lo <= self.actual <= self.corrected.hi

    @property
    def covered_raw(self) -> bool:
        return self.raw.lo <= self.actual <= self.raw.hi

    def forecast(self, which: str) -> float:
        """`which` is raw, corrected or a baseline name."""
        if which == "raw":
            return self.raw.point
        if which == "corrected":
            return self.corrected.point
        return self.baselines[which]

    def ape(self, which: str) -> float:
        """|forecast - actual| / max(actual, 1)."""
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
    #: sum |forecast - actual| / sum actual, by forecast ("corrected", "raw", baselines):
    #: the error weighted by volume, which small cells cannot dominate
    weighted_ape: dict[str, float] = field(default_factory=dict)
    #: sum of outcomes, and sum of each forecast: whether the total comes out right, the
    #: fair test where most outcomes are zero
    actual_sum: float = 0.0
    forecast_sum: dict[str, float] = field(default_factory=dict)


# --------------------------------------------------------------------------- data checks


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


@dataclass(frozen=True)
class Issue:
    code: IssueCode
    severity: Severity
    count: int
    detail: str


@dataclass(frozen=True)
class QualityReport:
    issues: tuple[Issue, ...] = ()

    @property
    def blocked(self) -> bool:
        return any(i.severity is Severity.BLOCK for i in self.issues)

    def to_json(self) -> str:
        return json.dumps(
            [
                {
                    "code": i.code.value,
                    "severity": i.severity.value,
                    "count": i.count,
                    "detail": i.detail,
                }
                for i in self.issues
            ]
        )

    @classmethod
    def from_json(cls, text: str) -> QualityReport:
        return cls(
            tuple(
                Issue(IssueCode(d["code"]), Severity(d["severity"]), d["count"], d["detail"])
                for d in json.loads(text)
            )
        )


# --------------------------------------------------------------------------- recommendations


@dataclass(frozen=True)
class Recommendation:
    """Derived from estimates by one pure rule; never stored. Only the verdict is stored."""

    recommendation_id: str
    action: str
    basis: tuple[str, ...]
    verdict: Literal["pending", "approved", "rejected"] = "pending"
