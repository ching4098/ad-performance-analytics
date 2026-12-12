export type AdperfContract =
  | EnvelopeRunPayload
  | EnvelopeCapabilitiesPayload
  | EnvelopeBriefPayload
  | EnvelopeChangesPayload
  | EnvelopeExplainPayload
  | EnvelopeTrackRecordPayload
  | EnvelopeHomePayload
  | EnvelopeCampaignPayload
  | EnvelopeSegmentsPayload
  | EnvelopeVersionPayload
  | EnvelopeUploadPreview
  | EnvelopeUploadCommitted
  | EnvelopeUploadsPayload
  | EnvelopeHelloPayload
  | EnvelopeJob
  | EnvelopeFinishedJob
  | EnvelopeJobsPayload
  | EnvelopeEventsPayload
  | EnvelopeComputing
  | EnvelopeStaleAnswer
  | EnvelopeFailed
  | EnvelopeEmpty
  | EnvelopeDecisionAnswer
  | EnvelopeRefusalPayload
  | EnvelopeSay;
export type Code =
  | "bad_day"
  | "future_day"
  | "since_after_answer"
  | "bad_number"
  | "out_of_range"
  | "bad_id"
  | "bad_text"
  | "bad_choice"
  | "bad_body"
  | "unknown_recommendation"
  | "unknown_upload"
  | "already_decided"
  | "unreadable_file"
  | "binary_file"
  | "empty_file"
  | "file_too_large"
  | "upload_blocked"
  | "ledger_missing"
  | "ledger_corrupt"
  | "ledger_locked"
  | "ledger_read_only"
  | "ledger_too_old"
  | "ledger_too_new"
  | "ledger_full"
  | "config_invalid"
  | "service_not_running"
  | "service_state_corrupt";

export interface EnvelopeRunPayload {
  as_of: string;
  command: string;
  contract: string;
  data: RunPayload;
}
export interface RunPayload {
  groups: (AvailableGroup | UnavailableGroup)[];
  newly_logged: number;
  quality: Issue[];
  recommendations: Rec[];
  totals: ForecastClaim[];
}
export interface AvailableGroup {
  analysis: AnalysisRef;
  claims: (ForecastClaim | RankedClaim)[];
  count: number;
  kind: "available";
  title: string;
  what: "forecasts" | "answers";
}
export interface AnalysisRef {
  name: string;
  params: string;
  version: number;
}
export interface ForecastClaim {
  kind: "forecast";
  metric: "conversions" | "clicks" | "ctr" | "cvr" | "cpa";
  number: Estimated | Settled | Unavailable;
  segment: SegmentRef;
  subject: Subject;
}
export interface Estimated {
  estimate_id: string;
  flags: ("thin" | "immature" | "uncalibrated" | "no_own_curve" | "no_season_precedent" | "final")[];
  resolves_on: string;
  say: Say;
  so_far: number;
  state: "estimated";
  value: Range;
}
export interface Say {
  code: string;
  text: string;
}
export interface Range {
  hi: number;
  level: number;
  lo: number;
  point: number;
}
export interface Settled {
  actual: number;
  estimate_id: string;
  in_range: boolean;
  resolved_on: string;
  say: Say;
  state: "settled";
}
export interface Unavailable {
  reasons: [Reason, ...Reason[]];
  state: "unavailable";
}
export interface Reason {
  code:
    | "no_cut"
    | "missing_column"
    | "needs_segment"
    | "too_few_segments"
    | "too_few_events"
    | "too_few_days"
    | "single_upload"
    | "needs_restated_history"
    | "metric_substituted"
    | "no_uploads"
    | "all_retracted";
  next_steps: NextStep[];
  reminders: Reminder[];
  say: Say;
}
export interface NextStep {
  command: string;
  label: string;
}
export interface Reminder {
  on: string;
  say: Say;
}
export interface SegmentRef {
  breakdown: string;
  values: string[];
}
export interface Subject {
  account_key: string;
  key: string;
  level: "campaign" | "ad";
  name: string;
  platform: string;
}
export interface RankedClaim {
  estimate_id: string;
  flags: ("thin" | "immature" | "uncalibrated" | "no_own_curve" | "no_season_precedent" | "final")[];
  kind: "ranked";
  metric: "conversions" | "clicks" | "ctr" | "cvr" | "cpa";
  rank: number;
  say: Say;
  segment: SegmentRef;
  subject: Subject;
  value: Range;
}
export interface UnavailableGroup {
  analysis: AnalysisRef;
  kind: "unavailable";
  reasons: [Reason, ...Reason[]];
  title: string;
}
export interface Issue {
  code:
    | "unmapped_breakdown"
    | "unparsed_numbers"
    | "unknown_headers"
    | "dropped_rows"
    | "impossible_counts"
    | "date_gaps"
    | "mixed_currency"
    | "cut_mismatch"
    | "restated_down"
    | "backfill_drift"
    | "measure_lost"
    | "negative_spend"
    | "future_rows"
    | "overlaps_upload";
  count: number;
  detail: string;
  overridable: boolean;
  severity: "block" | "warn" | "info";
}
export interface Rec {
  basis: string[];
  recommendation_id: string;
  say: Say;
  verdict: "pending" | "approved" | "rejected";
}
export interface EnvelopeCapabilitiesPayload {
  as_of: string;
  command: string;
  contract: string;
  data: CapabilitiesPayload;
}
export interface CapabilitiesPayload {
  capabilities: CapabilityRow[];
}
export interface CapabilityRow {
  analysis: AnalysisRef;
  availability: Supported | Unavailable;
  scope: ScopeRef;
  title: string;
}
export interface Supported {
  state: "supported";
}
export interface ScopeRef {
  breakdown: string;
  level: "campaign" | "ad";
}
export interface EnvelopeBriefPayload {
  as_of: string;
  command: string;
  contract: string;
  data: BriefPayload;
}
export interface BriefPayload {
  decided: Pick[];
  follow_ups: FollowUp[];
  held_back: number;
  items: Pick[];
  notes: Say[];
}
export interface Pick {
  confidence: Confidence;
  effect: Effect;
  favoured: PickSide;
  other: PickSide;
  recommendation_id: string;
  say: Say;
  verdict: "pending" | "approved" | "rejected";
  volume: Volume;
}
export interface Confidence {
  say: Say;
  value: number;
}
export interface Effect {
  metric: "conversions" | "clicks" | "ctr" | "cvr" | "cpa";
  range: Range;
  say: Say;
}
export interface PickSide {
  estimate_id: string;
  segment: SegmentRef;
}
export interface Volume {
  amount: number;
  unit: string;
}
export interface FollowUp {
  favoured: Settled;
  held: boolean;
  other: Settled;
  recommendation_id: string;
  say: Say;
}
export interface EnvelopeChangesPayload {
  as_of: string;
  command: string;
  contract: string;
  data: ChangesPayload;
}
export interface ChangesPayload {
  before: Window;
  campaigns: (ShiftChange | SteadyChange | TooEarlyChange)[];
  drivers: Driver[];
  still_to_arrive: number;
  summary: Say[];
  total: number;
  total_before: number;
  unmet: Reason[];
  window: Window;
}
export interface Window {
  end: string;
  start: string;
}
export interface ShiftChange {
  call: "shift";
  estimate_id: string;
  headline: Say;
  noise: Noise;
  path: Say[];
  subject: Subject;
  totals: ChangeTotals;
}
export interface Noise {
  model: "week" | "day";
  relative_range: number;
  z: number;
}
export interface ChangeTotals {
  cur: number;
  prev: number;
  range: Range;
  seen: number;
}
export interface SteadyChange {
  call: "steady";
  estimate_id: string;
  headline: Say;
  noise: Noise;
  path: Say[];
  subject: Subject;
  totals: ChangeTotals;
}
export interface TooEarlyChange {
  call: "too_early";
  check_on: string;
  estimate_id: string;
  headline: Say;
  noise: Noise;
  path: Say[];
  subject: Subject;
  totals: ChangeTotals;
}
export interface Driver {
  name: string;
  part: number;
}
export interface EnvelopeExplainPayload {
  as_of: string;
  command: string;
  contract: string;
  data: ExplainPayload;
}
export interface ExplainPayload {
  because: Say[];
  caveats: Say[];
  estimate_id: string;
  headline: Say;
  sources: UploadRow[];
  track_record: NoRecord | Calibrated;
  uploads: string[];
}
export interface UploadRow {
  breakdown: string[];
  file: string;
  known_at: string;
  platform: string;
  rows: number;
  state: "live" | "retracted";
  upload_id: string;
}
export interface NoRecord {
  state: "none";
}
export interface Calibrated {
  calibration: Calibration;
  say: Say;
  state: "calibrated";
}
export interface Calibration {
  bias: number;
  coverage_before: number;
  n_scored: number;
  widen: number;
}
export interface EnvelopeTrackRecordPayload {
  as_of: string;
  command: string;
  contract: string;
  data: TrackRecordPayload;
}
export interface TrackRecordPayload {
  by_made_at: Scored | NothingScored;
  by_size: Scored | NothingScored;
}
export interface Scored {
  kind: "scored";
  rows: TrackRecordRow[];
}
export interface TrackRecordRow {
  analysis: AnalysisRef;
  in_range: InRange;
  label: Honesty;
  median_error: MedianError;
  n: number;
  say: Say;
  stratum: string;
}
export interface InRange {
  corrected: number;
  hi: number;
  lo: number;
  raw: number;
  target: number;
}
export interface Honesty {
  code: "about_right" | "too_wide" | "too_narrow" | "too_few_to_judge";
  say: Say;
}
export interface MedianError {
  baselines: {
    [k: string]: number | undefined;
  };
  corrected: number;
  raw: number;
}
export interface NothingScored {
  kind: "nothing_scored";
  say: Say;
}
export interface EnvelopeHomePayload {
  as_of: string;
  command: string;
  contract: string;
  data: HomePayload;
}
export interface HomePayload {
  campaigns: CampaignRow[];
  total: number;
  unavailable: UnavailableGroup[];
  waiting: number;
}
export interface CampaignRow {
  figures: Figure[];
  subject: Subject;
}
export interface Figure {
  metric: "conversions" | "clicks" | "ctr" | "cvr" | "cpa";
  number: Estimated;
}
export interface EnvelopeCampaignPayload {
  as_of: string;
  command: string;
  contract: string;
  data: CampaignPayload;
}
export interface CampaignPayload {
  figures: Figure[];
  horizons: DaysGroup[];
  subject: Subject;
  unavailable: UnavailableGroup[];
}
export interface DaysGroup {
  analysis: AnalysisRef;
  days: DayForecast[];
  title: string;
}
export interface DayForecast {
  day: string;
  number: Estimated;
}
export interface EnvelopeSegmentsPayload {
  as_of: string;
  command: string;
  contract: string;
  data: SegmentsPayload;
}
export interface SegmentsPayload {
  cuts: SegmentCut[];
  subject: Subject;
  unavailable: UnavailableGroup[];
}
export interface SegmentCut {
  analysis: AnalysisRef;
  breakdown: string;
  lead: Clear | Unclear;
  metric: "conversions" | "clicks" | "ctr" | "cvr" | "cpa";
  ranked: RankedClaim[];
  title: string;
}
export interface Clear {
  rec: Rec;
  state: "clear";
}
export interface Unclear {
  say: Say;
  state: "unclear";
  why: "too_close" | "thin" | "alone";
}
export interface EnvelopeVersionPayload {
  as_of: string;
  command: string;
  contract: string;
  data: VersionPayload;
}
export interface VersionPayload {
  analyses: AnalysisRef[];
  contract: string;
  engine: string;
}
export interface EnvelopeUploadPreview {
  as_of: string;
  command: string;
  contract: string;
  data: UploadPreview;
}
export interface UploadPreview {
  already_loaded: boolean;
  blocked: boolean;
  breakdown: string[];
  file: string;
  first_day: string;
  ignored_headers: string[];
  known_at: string;
  last_day: string;
  level: "ok" | "warn" | "block";
  matched: MatchedField[];
  next_steps: NextStep[];
  platform: string;
  platform_choices: PlatformChoice[];
  platform_detected: boolean;
  quality: Issue[];
  rows: number;
  say: Say;
  upload_id: string;
}
export interface MatchedField {
  field: string;
  header: string;
}
export interface PlatformChoice {
  key: string;
  name: string;
}
export interface EnvelopeUploadCommitted {
  as_of: string;
  command: string;
  contract: string;
  data: UploadCommitted;
}
export interface UploadCommitted {
  already_loaded: boolean;
  restored: boolean;
  rows_written: number;
  say: Say;
  upload_id: string;
}
export interface EnvelopeUploadsPayload {
  as_of: string;
  command: string;
  contract: string;
  data: UploadsPayload;
}
export interface UploadsPayload {
  uploads: UploadRow[];
}
export interface EnvelopeHelloPayload {
  as_of: string;
  command: string;
  contract: string;
  data: HelloPayload;
}
export interface HelloPayload {
  contract: string;
  engine: string;
  service_id: string;
}
export interface EnvelopeJob {
  as_of: string;
  command: string;
  contract: string;
  data: Job;
}
export interface Job {
  id: string;
  kind: "commit_upload" | "decide" | "recompute";
  say: Say;
  state: "queued" | "running" | "done" | "failed";
}
export interface EnvelopeFinishedJob {
  as_of: string;
  command: string;
  contract: string;
  data: FinishedJob;
}
export interface FinishedJob {
  id: string;
  kind: "commit_upload" | "decide" | "recompute";
  result:
    | EnvelopeDecisionAnswer
    | EnvelopeUploadCommitted
    | EnvelopeRunPayload
    | EnvelopeBriefPayload
    | EnvelopeChangesPayload
    | EnvelopeTrackRecordPayload
    | EnvelopeCapabilitiesPayload
    | EnvelopeHomePayload
    | EnvelopeCampaignPayload
    | EnvelopeSegmentsPayload;
  say: Say;
  state: "queued" | "running" | "done" | "failed";
}
export interface EnvelopeDecisionAnswer {
  as_of: string;
  command: string;
  contract: string;
  data: DecisionAnswer;
}
export interface DecisionAnswer {
  basis: string[];
  outcome: "recorded" | "already_recorded";
  recommendation_id: string;
  say: Say;
  verdict: "pending" | "approved" | "rejected";
}
export interface EnvelopeJobsPayload {
  as_of: string;
  command: string;
  contract: string;
  data: JobsPayload;
}
export interface JobsPayload {
  jobs: Job[];
}
export interface EnvelopeEventsPayload {
  as_of: string;
  command: string;
  contract: string;
  data: EventsPayload;
}
export interface EventsPayload {
  cursor: number;
  events: (JobChanged | LedgerChanged)[];
}
export interface JobChanged {
  id: number;
  job: Job;
  kind: "job_changed";
}
export interface LedgerChanged {
  id: number;
  kind: "ledger_changed";
  reason: "upload" | "decision" | "recompute";
  revision: number;
}
export interface EnvelopeComputing {
  as_of: string;
  command: string;
  contract: string;
  data: Computing;
}
export interface Computing {
  job: Job;
  state: "computing";
}
export interface EnvelopeStaleAnswer {
  as_of: string;
  command: string;
  contract: string;
  data: StaleAnswer;
}
export interface StaleAnswer {
  answer:
    | EnvelopeRunPayload
    | EnvelopeCapabilitiesPayload
    | EnvelopeBriefPayload
    | EnvelopeChangesPayload
    | EnvelopeTrackRecordPayload
    | EnvelopeHomePayload
    | EnvelopeCampaignPayload
    | EnvelopeSegmentsPayload;
  job: Job;
  state: "stale";
}
export interface EnvelopeFailed {
  as_of: string;
  command: string;
  contract: string;
  data: Failed;
}
export interface Failed {
  job: Job;
  say: Say;
  state: "failed";
}
export interface EnvelopeEmpty {
  as_of: string;
  command: string;
  contract: string;
  data: Empty;
}
export interface Empty {
  reason: Reason;
  state: "empty";
}
export interface EnvelopeRefusalPayload {
  as_of: string;
  command: string;
  contract: string;
  data: RefusalPayload;
}
export interface RefusalPayload {
  code: string;
  field: string;
  kind: Code;
  next_steps: NextStep[];
  text: string;
}
export interface EnvelopeSay {
  as_of: string;
  command: string;
  contract: string;
  data: Say;
}
