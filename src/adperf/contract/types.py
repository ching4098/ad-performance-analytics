from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag

CONTRACT_VERSION: Final = "1.16.0"

Flag = Literal["thin", "immature", "uncalibrated", "no_own_curve", "no_season_precedent", "final"]
Metric = Literal["conversions", "clicks", "ctr", "cvr", "cpa"]
ReasonCode = Literal[
    "no_cut",
    "missing_column",
    "needs_segment",
    "too_few_segments",
    "too_few_events",
    "too_few_days",
    "single_upload",
    "needs_restated_history",
    "metric_substituted",
    "no_uploads",
    "all_retracted",
]
IssueCode = Literal[
    "unmapped_breakdown",
    "unparsed_numbers",
    "unknown_headers",
    "dropped_rows",
    "impossible_counts",
    "date_gaps",
    "mixed_currency",
    "cut_mismatch",
    "restated_down",
    "backfill_drift",
    "measure_lost",
    "negative_spend",
    "future_rows",
    "overlaps_upload",
]
Severity = Literal["block", "warn", "info"]
PreviewLevel = Literal["ok", "warn", "block"]
Level = Literal["campaign", "ad"]
Verdict = Literal["pending", "approved", "rejected"]
DecisionOutcome = Literal["recorded", "already_recorded"]
Call = Literal["shift", "steady", "too_early"]
HonestyCode = Literal["about_right", "too_wide", "too_narrow", "too_few_to_judge"]
JobKind = Literal["commit_upload", "decide", "recompute"]
JobState = Literal["queued", "running", "done", "failed"]
LedgerReason = Literal["upload", "decision", "recompute"]


class Code(StrEnum):
    bad_day = "bad_day"
    future_day = "future_day"
    since_after_answer = "since_after_answer"
    bad_number = "bad_number"
    out_of_range = "out_of_range"
    bad_id = "bad_id"
    bad_text = "bad_text"
    bad_choice = "bad_choice"
    bad_body = "bad_body"
    unknown_recommendation = "unknown_recommendation"
    unknown_upload = "unknown_upload"
    already_decided = "already_decided"
    unreadable_file = "unreadable_file"
    binary_file = "binary_file"
    empty_file = "empty_file"
    file_too_large = "file_too_large"
    upload_blocked = "upload_blocked"
    ledger_missing = "ledger_missing"
    ledger_corrupt = "ledger_corrupt"
    ledger_locked = "ledger_locked"
    ledger_read_only = "ledger_read_only"
    ledger_too_old = "ledger_too_old"
    ledger_too_new = "ledger_too_new"
    ledger_full = "ledger_full"
    config_invalid = "config_invalid"
    service_not_running = "service_not_running"
    service_state_corrupt = "service_state_corrupt"


class Wire(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, allow_inf_nan=False)


class Say(Wire):
    code: str
    text: str


class Range(Wire):
    point: float
    lo: float
    hi: float
    level: float


class NextStep(Wire):
    label: str
    command: str


class RefusalPayload(Say):
    kind: Code
    field: str
    next_steps: list[NextStep]


class AnalysisRef(Wire):
    name: str
    version: int
    params: str


class SegmentRef(Wire):
    breakdown: str
    values: list[str]


class Subject(Wire):
    platform: str
    account_key: str
    level: Level
    key: str
    name: str


class Estimated(Wire):
    state: Literal["estimated"]
    estimate_id: str
    value: Range
    so_far: float
    resolves_on: date
    flags: list[Flag]
    say: Say


class Settled(Wire):
    state: Literal["settled"]
    estimate_id: str
    actual: float
    resolved_on: date
    in_range: bool
    say: Say


class Reminder(Wire):
    on: date
    say: Say


class Reason(Wire):
    code: ReasonCode
    say: Say
    next_steps: list[NextStep]
    reminders: list[Reminder]


Reasons = Annotated[list[Reason], Field(min_length=1)]


class Unavailable(Wire):
    state: Literal["unavailable"]
    reasons: Reasons


Number = Annotated[Estimated | Settled | Unavailable, Field(discriminator="state")]


class ForecastClaim(Wire):
    kind: Literal["forecast"]
    subject: Subject
    metric: Metric
    segment: SegmentRef
    number: Number


class RankedClaim(Wire):
    kind: Literal["ranked"]
    subject: Subject
    metric: Metric
    segment: SegmentRef
    estimate_id: str
    rank: int
    value: Range
    flags: list[Flag]
    say: Say


Claim = Annotated[ForecastClaim | RankedClaim, Field(discriminator="kind")]


class Issue(Wire):
    code: IssueCode
    severity: Severity
    count: int
    detail: str
    overridable: bool


class Rec(Wire):
    recommendation_id: str
    verdict: Verdict
    say: Say
    basis: list[str]


class DecisionAnswer(Rec):
    outcome: DecisionOutcome


class AvailableGroup(Wire):
    kind: Literal["available"]
    what: Literal["forecasts", "answers"]
    analysis: AnalysisRef
    title: str
    count: int
    claims: list[Claim]


class UnavailableGroup(Wire):
    kind: Literal["unavailable"]
    analysis: AnalysisRef
    title: str
    reasons: Reasons


Group = Annotated[AvailableGroup | UnavailableGroup, Field(discriminator="kind")]


class RunPayload(Wire):
    quality: list[Issue]
    totals: list[ForecastClaim]
    groups: list[Group]
    recommendations: list[Rec]
    newly_logged: int


class Figure(Wire):
    metric: Metric
    number: Estimated


class CampaignRow(Wire):
    subject: Subject
    figures: list[Figure]


class HomePayload(Wire):
    campaigns: list[CampaignRow]
    total: int
    waiting: int
    unavailable: list[UnavailableGroup]


class DayForecast(Wire):
    day: date
    number: Estimated


class DaysGroup(Wire):
    analysis: AnalysisRef
    title: str
    days: list[DayForecast]


class CampaignPayload(Wire):
    subject: Subject
    figures: list[Figure]
    horizons: list[DaysGroup]
    unavailable: list[UnavailableGroup]


class Clear(Wire):
    state: Literal["clear"]
    rec: Rec


class Unclear(Wire):
    state: Literal["unclear"]
    why: Literal["too_close", "thin", "alone"]
    say: Say


Lead = Annotated[Clear | Unclear, Field(discriminator="state")]


class SegmentCut(Wire):
    analysis: AnalysisRef
    title: str
    breakdown: str
    metric: Metric
    ranked: list[RankedClaim]
    lead: Lead


class SegmentsPayload(Wire):
    subject: Subject
    cuts: list[SegmentCut]
    unavailable: list[UnavailableGroup]


class ScopeRef(Wire):
    level: Level
    breakdown: str


class Supported(Wire):
    state: Literal["supported"]


Availability = Annotated[Supported | Unavailable, Field(discriminator="state")]


class CapabilityRow(Wire):
    analysis: AnalysisRef
    title: str
    scope: ScopeRef
    availability: Availability


class CapabilitiesPayload(Wire):
    capabilities: list[CapabilityRow]


class PickSide(Wire):
    estimate_id: str
    segment: SegmentRef


class Volume(Wire):
    amount: float
    unit: str


class Effect(Wire):
    metric: Metric
    range: Range
    say: Say


class Confidence(Wire):
    value: float
    say: Say


class Pick(Wire):
    recommendation_id: str
    verdict: Verdict
    say: Say
    favoured: PickSide
    other: PickSide
    volume: Volume
    effect: Effect
    confidence: Confidence


class FollowUp(Wire):
    recommendation_id: str
    say: Say
    favoured: Settled
    other: Settled
    held: bool


class BriefPayload(Wire):
    items: list[Pick]
    held_back: int
    notes: list[Say]
    follow_ups: list[FollowUp]
    decided: list[Pick]


class Window(Wire):
    start: date
    end: date


class Driver(Wire):
    name: str
    part: float


class ChangeTotals(Wire):
    cur: float
    prev: float
    seen: float
    range: Range


class Noise(Wire):
    model: Literal["week", "day"]
    relative_range: float
    z: float


class ChangeBase(Wire):
    estimate_id: str
    subject: Subject
    totals: ChangeTotals
    noise: Noise
    headline: Say
    path: list[Say]


class ShiftChange(ChangeBase):
    call: Literal["shift"]


class SteadyChange(ChangeBase):
    call: Literal["steady"]


class TooEarlyChange(ChangeBase):
    call: Literal["too_early"]
    check_on: date


Change = Annotated[ShiftChange | SteadyChange | TooEarlyChange, Field(discriminator="call")]


class ChangesPayload(Wire):
    window: Window
    before: Window
    total_before: float
    total: float
    still_to_arrive: float
    drivers: list[Driver]
    summary: list[Say]
    campaigns: list[Change]
    unmet: list[Reason]


class Calibration(Wire):
    n_scored: int
    coverage_before: float
    bias: float
    widen: float


class NoRecord(Wire):
    state: Literal["none"]


class Calibrated(Wire):
    state: Literal["calibrated"]
    say: Say
    calibration: Calibration


Record = Annotated[NoRecord | Calibrated, Field(discriminator="state")]


class UploadRow(Wire):
    upload_id: str
    file: str
    platform: str
    breakdown: list[str]
    known_at: date
    rows: int
    state: Literal["live", "retracted"]


class ExplainPayload(Wire):
    estimate_id: str
    headline: Say
    because: list[Say]
    caveats: list[Say]
    track_record: Record
    uploads: list[str]
    sources: list[UploadRow]


class InRange(Wire):
    target: float
    corrected: float
    raw: float
    lo: float
    hi: float


class MedianError(Wire):
    corrected: float
    raw: float
    baselines: dict[str, float]


class Honesty(Wire):
    code: HonestyCode
    say: Say


class TrackRecordRow(Wire):
    analysis: AnalysisRef
    stratum: str
    n: int
    in_range: InRange
    median_error: MedianError
    label: Honesty
    say: Say


class Scored(Wire):
    kind: Literal["scored"]
    rows: list[TrackRecordRow]


class NothingScored(Wire):
    kind: Literal["nothing_scored"]
    say: Say


Table = Annotated[Scored | NothingScored, Field(discriminator="kind")]


class TrackRecordPayload(Wire):
    by_made_at: Table
    by_size: Table


class VersionPayload(Wire):
    contract: str
    engine: str
    analyses: list[AnalysisRef]


class MatchedField(Wire):
    field: str
    header: str


class PlatformChoice(Wire):
    key: str
    name: str


class UploadPreview(Wire):
    upload_id: str
    file: str
    platform: str
    platform_detected: bool
    platform_choices: list[PlatformChoice]
    known_at: date
    breakdown: list[str]
    rows: int
    first_day: date
    last_day: date
    matched: list[MatchedField]
    ignored_headers: list[str]
    quality: list[Issue]
    level: PreviewLevel
    blocked: bool
    already_loaded: bool
    say: Say
    next_steps: list[NextStep]


class UploadCommitted(Wire):
    upload_id: str
    rows_written: int
    already_loaded: bool
    restored: bool
    say: Say


class UploadsPayload(Wire):
    uploads: list[UploadRow]


class HelloPayload(Wire):
    contract: str
    engine: str
    service_id: str


class Job(Wire):
    id: str
    kind: JobKind
    state: JobState
    say: Say


class JobsPayload(Wire):
    jobs: list[Job]


class JobChanged(Wire):
    kind: Literal["job_changed"]
    id: int
    job: Job


class LedgerChanged(Wire):
    kind: Literal["ledger_changed"]
    id: int
    revision: int
    reason: LedgerReason


Event = Annotated[JobChanged | LedgerChanged, Field(discriminator="kind")]


class EventsPayload(Wire):
    cursor: int
    events: list[Event]


class Envelope[P: Wire](Wire):
    contract: str
    command: str
    as_of: date
    data: P


AnswerEnvelope = (
    Envelope[RunPayload]
    | Envelope[CapabilitiesPayload]
    | Envelope[BriefPayload]
    | Envelope[ChangesPayload]
    | Envelope[TrackRecordPayload]
    | Envelope[HomePayload]
    | Envelope[CampaignPayload]
    | Envelope[SegmentsPayload]
)


def _result_command(value: Any) -> str | None:
    command = value.get("command") if isinstance(value, dict) else getattr(value, "command", None)
    return command if isinstance(command, str) else None


JobResult = Annotated[
    Annotated[Envelope[DecisionAnswer], Tag("decision")]
    | Annotated[Envelope[UploadCommitted], Tag("upload.commit")]
    | Annotated[Envelope[RunPayload], Tag("run")]
    | Annotated[Envelope[BriefPayload], Tag("brief")]
    | Annotated[Envelope[ChangesPayload], Tag("changes")]
    | Annotated[Envelope[TrackRecordPayload], Tag("track-record")]
    | Annotated[Envelope[CapabilitiesPayload], Tag("capabilities")]
    | Annotated[Envelope[HomePayload], Tag("home")]
    | Annotated[Envelope[CampaignPayload], Tag("campaign")]
    | Annotated[Envelope[SegmentsPayload], Tag("segments")],
    Discriminator(_result_command),
]


class FinishedJob(Job):
    result: JobResult


class Computing(Wire):
    state: Literal["computing"]
    job: Job


class StaleAnswer(Wire):
    state: Literal["stale"]
    job: Job
    answer: AnswerEnvelope


class Empty(Wire):
    state: Literal["empty"]
    reason: Reason


class Failed(Wire):
    state: Literal["failed"]
    job: Job
    say: Say


AnyEnvelope = (
    Envelope[RunPayload]
    | Envelope[CapabilitiesPayload]
    | Envelope[BriefPayload]
    | Envelope[ChangesPayload]
    | Envelope[ExplainPayload]
    | Envelope[TrackRecordPayload]
    | Envelope[HomePayload]
    | Envelope[CampaignPayload]
    | Envelope[SegmentsPayload]
    | Envelope[VersionPayload]
    | Envelope[UploadPreview]
    | Envelope[UploadCommitted]
    | Envelope[UploadsPayload]
    | Envelope[HelloPayload]
    | Envelope[Job]
    | Envelope[FinishedJob]
    | Envelope[JobsPayload]
    | Envelope[EventsPayload]
    | Envelope[Computing]
    | Envelope[StaleAnswer]
    | Envelope[Failed]
    | Envelope[Empty]
    | Envelope[DecisionAnswer]
    | Envelope[RefusalPayload]
    | Envelope[Say]
)
