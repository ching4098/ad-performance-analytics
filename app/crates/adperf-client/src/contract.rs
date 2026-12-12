#![allow(clippy::all, clippy::pedantic, unused_imports, dead_code)]

#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum AdperfContract {
    FinishedJob(EnvelopeFinishedJob),
    RunPayload(EnvelopeRunPayload),
    CapabilitiesPayload(EnvelopeCapabilitiesPayload),
    BriefPayload(EnvelopeBriefPayload),
    ChangesPayload(EnvelopeChangesPayload),
    ExplainPayload(EnvelopeExplainPayload),
    TrackRecordPayload(EnvelopeTrackRecordPayload),
    HomePayload(EnvelopeHomePayload),
    CampaignPayload(EnvelopeCampaignPayload),
    SegmentsPayload(EnvelopeSegmentsPayload),
    VersionPayload(EnvelopeVersionPayload),
    UploadPreview(EnvelopeUploadPreview),
    UploadCommitted(EnvelopeUploadCommitted),
    UploadsPayload(EnvelopeUploadsPayload),
    HelloPayload(EnvelopeHelloPayload),
    Job(EnvelopeJob),
    JobsPayload(EnvelopeJobsPayload),
    EventsPayload(EnvelopeEventsPayload),
    Computing(EnvelopeComputing),
    StaleAnswer(EnvelopeStaleAnswer),
    Failed(EnvelopeFailed),
    Empty(EnvelopeEmpty),
    DecisionAnswer(EnvelopeDecisionAnswer),
    RefusalPayload(EnvelopeRefusalPayload),
    Say(EnvelopeSay),
}
impl ::std::convert::From<EnvelopeFinishedJob> for AdperfContract {
    fn from(value: EnvelopeFinishedJob) -> Self {
        Self::FinishedJob(value)
    }
}
impl ::std::convert::From<EnvelopeRunPayload> for AdperfContract {
    fn from(value: EnvelopeRunPayload) -> Self {
        Self::RunPayload(value)
    }
}
impl ::std::convert::From<EnvelopeCapabilitiesPayload> for AdperfContract {
    fn from(value: EnvelopeCapabilitiesPayload) -> Self {
        Self::CapabilitiesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeBriefPayload> for AdperfContract {
    fn from(value: EnvelopeBriefPayload) -> Self {
        Self::BriefPayload(value)
    }
}
impl ::std::convert::From<EnvelopeChangesPayload> for AdperfContract {
    fn from(value: EnvelopeChangesPayload) -> Self {
        Self::ChangesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeExplainPayload> for AdperfContract {
    fn from(value: EnvelopeExplainPayload) -> Self {
        Self::ExplainPayload(value)
    }
}
impl ::std::convert::From<EnvelopeTrackRecordPayload> for AdperfContract {
    fn from(value: EnvelopeTrackRecordPayload) -> Self {
        Self::TrackRecordPayload(value)
    }
}
impl ::std::convert::From<EnvelopeHomePayload> for AdperfContract {
    fn from(value: EnvelopeHomePayload) -> Self {
        Self::HomePayload(value)
    }
}
impl ::std::convert::From<EnvelopeCampaignPayload> for AdperfContract {
    fn from(value: EnvelopeCampaignPayload) -> Self {
        Self::CampaignPayload(value)
    }
}
impl ::std::convert::From<EnvelopeSegmentsPayload> for AdperfContract {
    fn from(value: EnvelopeSegmentsPayload) -> Self {
        Self::SegmentsPayload(value)
    }
}
impl ::std::convert::From<EnvelopeVersionPayload> for AdperfContract {
    fn from(value: EnvelopeVersionPayload) -> Self {
        Self::VersionPayload(value)
    }
}
impl ::std::convert::From<EnvelopeUploadPreview> for AdperfContract {
    fn from(value: EnvelopeUploadPreview) -> Self {
        Self::UploadPreview(value)
    }
}
impl ::std::convert::From<EnvelopeUploadCommitted> for AdperfContract {
    fn from(value: EnvelopeUploadCommitted) -> Self {
        Self::UploadCommitted(value)
    }
}
impl ::std::convert::From<EnvelopeUploadsPayload> for AdperfContract {
    fn from(value: EnvelopeUploadsPayload) -> Self {
        Self::UploadsPayload(value)
    }
}
impl ::std::convert::From<EnvelopeHelloPayload> for AdperfContract {
    fn from(value: EnvelopeHelloPayload) -> Self {
        Self::HelloPayload(value)
    }
}
impl ::std::convert::From<EnvelopeJob> for AdperfContract {
    fn from(value: EnvelopeJob) -> Self {
        Self::Job(value)
    }
}
impl ::std::convert::From<EnvelopeJobsPayload> for AdperfContract {
    fn from(value: EnvelopeJobsPayload) -> Self {
        Self::JobsPayload(value)
    }
}
impl ::std::convert::From<EnvelopeEventsPayload> for AdperfContract {
    fn from(value: EnvelopeEventsPayload) -> Self {
        Self::EventsPayload(value)
    }
}
impl ::std::convert::From<EnvelopeComputing> for AdperfContract {
    fn from(value: EnvelopeComputing) -> Self {
        Self::Computing(value)
    }
}
impl ::std::convert::From<EnvelopeStaleAnswer> for AdperfContract {
    fn from(value: EnvelopeStaleAnswer) -> Self {
        Self::StaleAnswer(value)
    }
}
impl ::std::convert::From<EnvelopeFailed> for AdperfContract {
    fn from(value: EnvelopeFailed) -> Self {
        Self::Failed(value)
    }
}
impl ::std::convert::From<EnvelopeEmpty> for AdperfContract {
    fn from(value: EnvelopeEmpty) -> Self {
        Self::Empty(value)
    }
}
impl ::std::convert::From<EnvelopeDecisionAnswer> for AdperfContract {
    fn from(value: EnvelopeDecisionAnswer) -> Self {
        Self::DecisionAnswer(value)
    }
}
impl ::std::convert::From<EnvelopeRefusalPayload> for AdperfContract {
    fn from(value: EnvelopeRefusalPayload) -> Self {
        Self::RefusalPayload(value)
    }
}
impl ::std::convert::From<EnvelopeSay> for AdperfContract {
    fn from(value: EnvelopeSay) -> Self {
        Self::Say(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct AnalysisRef {
    pub name: ::std::string::String,
    pub params: ::std::string::String,
    pub version: i64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct AvailableGroup {
    pub analysis: AnalysisRef,
    pub claims: ::std::vec::Vec<AvailableGroupClaimsItem>,
    pub count: i64,
    pub kind: AvailableGroupKind,
    pub title: ::std::string::String,
    pub what: AvailableGroupWhat,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum AvailableGroupClaimsItem {
    ForecastClaim(ForecastClaim),
    RankedClaim(RankedClaim),
}
impl ::std::convert::From<ForecastClaim> for AvailableGroupClaimsItem {
    fn from(value: ForecastClaim) -> Self {
        Self::ForecastClaim(value)
    }
}
impl ::std::convert::From<RankedClaim> for AvailableGroupClaimsItem {
    fn from(value: RankedClaim) -> Self {
        Self::RankedClaim(value)
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum AvailableGroupKind {
    #[serde(rename = "available")]
    Available,
}
impl ::std::fmt::Display for AvailableGroupKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Available => f.write_str("available"),
        }
    }
}
impl ::std::str::FromStr for AvailableGroupKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "available" => Ok(Self::Available),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for AvailableGroupKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for AvailableGroupKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum AvailableGroupWhat {
    #[serde(rename = "forecasts")]
    Forecasts,
    #[serde(rename = "answers")]
    Answers,
}
impl ::std::fmt::Display for AvailableGroupWhat {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Forecasts => f.write_str("forecasts"),
            Self::Answers => f.write_str("answers"),
        }
    }
}
impl ::std::str::FromStr for AvailableGroupWhat {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "forecasts" => Ok(Self::Forecasts),
            "answers" => Ok(Self::Answers),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for AvailableGroupWhat {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for AvailableGroupWhat {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct BriefPayload {
    pub decided: ::std::vec::Vec<Pick>,
    pub follow_ups: ::std::vec::Vec<FollowUp>,
    pub held_back: i64,
    pub items: ::std::vec::Vec<Pick>,
    pub notes: ::std::vec::Vec<Say>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Calibrated {
    pub calibration: Calibration,
    pub say: Say,
    pub state: CalibratedState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum CalibratedState {
    #[serde(rename = "calibrated")]
    Calibrated,
}
impl ::std::fmt::Display for CalibratedState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Calibrated => f.write_str("calibrated"),
        }
    }
}
impl ::std::str::FromStr for CalibratedState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "calibrated" => Ok(Self::Calibrated),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for CalibratedState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for CalibratedState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Calibration {
    pub bias: f64,
    pub coverage_before: f64,
    pub n_scored: i64,
    pub widen: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct CampaignPayload {
    pub figures: ::std::vec::Vec<Figure>,
    pub horizons: ::std::vec::Vec<DaysGroup>,
    pub subject: Subject,
    pub unavailable: ::std::vec::Vec<UnavailableGroup>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct CampaignRow {
    pub figures: ::std::vec::Vec<Figure>,
    pub subject: Subject,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct CapabilitiesPayload {
    pub capabilities: ::std::vec::Vec<CapabilityRow>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct CapabilityRow {
    pub analysis: AnalysisRef,
    pub availability: CapabilityRowAvailability,
    pub scope: ScopeRef,
    pub title: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum CapabilityRowAvailability {
    Supported(Supported),
    Unavailable(Unavailable),
}
impl ::std::convert::From<Supported> for CapabilityRowAvailability {
    fn from(value: Supported) -> Self {
        Self::Supported(value)
    }
}
impl ::std::convert::From<Unavailable> for CapabilityRowAvailability {
    fn from(value: Unavailable) -> Self {
        Self::Unavailable(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ChangeTotals {
    pub cur: f64,
    pub prev: f64,
    pub range: Range,
    pub seen: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug, Default)]
pub struct ChangesParams {
    #[serde(skip_serializing_if = "::std::option::Option::is_none")]
    pub as_of: ::std::option::Option<::chrono::naive::NaiveDate>,
    #[serde(skip_serializing_if = "::std::option::Option::is_none")]
    pub since: ::std::option::Option<::chrono::naive::NaiveDate>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ChangesPayload {
    pub before: Window,
    pub campaigns: ::std::vec::Vec<ChangesPayloadCampaignsItem>,
    pub drivers: ::std::vec::Vec<Driver>,
    pub still_to_arrive: f64,
    pub summary: ::std::vec::Vec<Say>,
    pub total: f64,
    pub total_before: f64,
    pub unmet: ::std::vec::Vec<Reason>,
    pub window: Window,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum ChangesPayloadCampaignsItem {
    ShiftChange(ShiftChange),
    SteadyChange(SteadyChange),
    TooEarlyChange(TooEarlyChange),
}
impl ::std::convert::From<ShiftChange> for ChangesPayloadCampaignsItem {
    fn from(value: ShiftChange) -> Self {
        Self::ShiftChange(value)
    }
}
impl ::std::convert::From<SteadyChange> for ChangesPayloadCampaignsItem {
    fn from(value: SteadyChange) -> Self {
        Self::SteadyChange(value)
    }
}
impl ::std::convert::From<TooEarlyChange> for ChangesPayloadCampaignsItem {
    fn from(value: TooEarlyChange) -> Self {
        Self::TooEarlyChange(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Clear {
    pub rec: Rec,
    pub state: ClearState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ClearState {
    #[serde(rename = "clear")]
    Clear,
}
impl ::std::fmt::Display for ClearState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Clear => f.write_str("clear"),
        }
    }
}
impl ::std::str::FromStr for ClearState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "clear" => Ok(Self::Clear),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ClearState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ClearState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum Code {
    #[serde(rename = "bad_day")]
    BadDay,
    #[serde(rename = "future_day")]
    FutureDay,
    #[serde(rename = "since_after_answer")]
    SinceAfterAnswer,
    #[serde(rename = "bad_number")]
    BadNumber,
    #[serde(rename = "out_of_range")]
    OutOfRange,
    #[serde(rename = "bad_id")]
    BadId,
    #[serde(rename = "bad_text")]
    BadText,
    #[serde(rename = "bad_choice")]
    BadChoice,
    #[serde(rename = "bad_body")]
    BadBody,
    #[serde(rename = "unknown_recommendation")]
    UnknownRecommendation,
    #[serde(rename = "unknown_upload")]
    UnknownUpload,
    #[serde(rename = "already_decided")]
    AlreadyDecided,
    #[serde(rename = "unreadable_file")]
    UnreadableFile,
    #[serde(rename = "binary_file")]
    BinaryFile,
    #[serde(rename = "empty_file")]
    EmptyFile,
    #[serde(rename = "file_too_large")]
    FileTooLarge,
    #[serde(rename = "upload_blocked")]
    UploadBlocked,
    #[serde(rename = "ledger_missing")]
    LedgerMissing,
    #[serde(rename = "ledger_corrupt")]
    LedgerCorrupt,
    #[serde(rename = "ledger_locked")]
    LedgerLocked,
    #[serde(rename = "ledger_read_only")]
    LedgerReadOnly,
    #[serde(rename = "ledger_too_old")]
    LedgerTooOld,
    #[serde(rename = "ledger_too_new")]
    LedgerTooNew,
    #[serde(rename = "ledger_full")]
    LedgerFull,
    #[serde(rename = "config_invalid")]
    ConfigInvalid,
    #[serde(rename = "service_not_running")]
    ServiceNotRunning,
    #[serde(rename = "service_state_corrupt")]
    ServiceStateCorrupt,
}
impl ::std::fmt::Display for Code {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::BadDay => f.write_str("bad_day"),
            Self::FutureDay => f.write_str("future_day"),
            Self::SinceAfterAnswer => f.write_str("since_after_answer"),
            Self::BadNumber => f.write_str("bad_number"),
            Self::OutOfRange => f.write_str("out_of_range"),
            Self::BadId => f.write_str("bad_id"),
            Self::BadText => f.write_str("bad_text"),
            Self::BadChoice => f.write_str("bad_choice"),
            Self::BadBody => f.write_str("bad_body"),
            Self::UnknownRecommendation => f.write_str("unknown_recommendation"),
            Self::UnknownUpload => f.write_str("unknown_upload"),
            Self::AlreadyDecided => f.write_str("already_decided"),
            Self::UnreadableFile => f.write_str("unreadable_file"),
            Self::BinaryFile => f.write_str("binary_file"),
            Self::EmptyFile => f.write_str("empty_file"),
            Self::FileTooLarge => f.write_str("file_too_large"),
            Self::UploadBlocked => f.write_str("upload_blocked"),
            Self::LedgerMissing => f.write_str("ledger_missing"),
            Self::LedgerCorrupt => f.write_str("ledger_corrupt"),
            Self::LedgerLocked => f.write_str("ledger_locked"),
            Self::LedgerReadOnly => f.write_str("ledger_read_only"),
            Self::LedgerTooOld => f.write_str("ledger_too_old"),
            Self::LedgerTooNew => f.write_str("ledger_too_new"),
            Self::LedgerFull => f.write_str("ledger_full"),
            Self::ConfigInvalid => f.write_str("config_invalid"),
            Self::ServiceNotRunning => f.write_str("service_not_running"),
            Self::ServiceStateCorrupt => f.write_str("service_state_corrupt"),
        }
    }
}
impl ::std::str::FromStr for Code {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "bad_day" => Ok(Self::BadDay),
            "future_day" => Ok(Self::FutureDay),
            "since_after_answer" => Ok(Self::SinceAfterAnswer),
            "bad_number" => Ok(Self::BadNumber),
            "out_of_range" => Ok(Self::OutOfRange),
            "bad_id" => Ok(Self::BadId),
            "bad_text" => Ok(Self::BadText),
            "bad_choice" => Ok(Self::BadChoice),
            "bad_body" => Ok(Self::BadBody),
            "unknown_recommendation" => Ok(Self::UnknownRecommendation),
            "unknown_upload" => Ok(Self::UnknownUpload),
            "already_decided" => Ok(Self::AlreadyDecided),
            "unreadable_file" => Ok(Self::UnreadableFile),
            "binary_file" => Ok(Self::BinaryFile),
            "empty_file" => Ok(Self::EmptyFile),
            "file_too_large" => Ok(Self::FileTooLarge),
            "upload_blocked" => Ok(Self::UploadBlocked),
            "ledger_missing" => Ok(Self::LedgerMissing),
            "ledger_corrupt" => Ok(Self::LedgerCorrupt),
            "ledger_locked" => Ok(Self::LedgerLocked),
            "ledger_read_only" => Ok(Self::LedgerReadOnly),
            "ledger_too_old" => Ok(Self::LedgerTooOld),
            "ledger_too_new" => Ok(Self::LedgerTooNew),
            "ledger_full" => Ok(Self::LedgerFull),
            "config_invalid" => Ok(Self::ConfigInvalid),
            "service_not_running" => Ok(Self::ServiceNotRunning),
            "service_state_corrupt" => Ok(Self::ServiceStateCorrupt),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for Code {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for Code {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Computing {
    pub job: Job,
    pub state: ComputingState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ComputingState {
    #[serde(rename = "computing")]
    Computing,
}
impl ::std::fmt::Display for ComputingState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Computing => f.write_str("computing"),
        }
    }
}
impl ::std::str::FromStr for ComputingState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "computing" => Ok(Self::Computing),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ComputingState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ComputingState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Confidence {
    pub say: Say,
    pub value: f64,
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct Currency(::std::string::String);
impl ::std::ops::Deref for Currency {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<Currency> for ::std::string::String {
    fn from(value: Currency) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for Currency {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for Currency {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 3usize {
            return Err("longer than 3 characters".into());
        }
        if value.chars().count() < 3usize {
            return Err("shorter than 3 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| ::regress::Regex::with_flags("^[A-Z]{3}$", "u").unwrap());
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^[A-Z]{3}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for Currency {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for Currency {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(transparent)]
pub struct Day(pub ::chrono::naive::NaiveDate);
impl ::std::ops::Deref for Day {
    type Target = ::chrono::naive::NaiveDate;
    fn deref(&self) -> &::chrono::naive::NaiveDate {
        &self.0
    }
}
impl ::std::convert::From<Day> for ::chrono::naive::NaiveDate {
    fn from(value: Day) -> Self {
        value.0
    }
}
impl ::std::convert::From<::chrono::naive::NaiveDate> for Day {
    fn from(value: ::chrono::naive::NaiveDate) -> Self {
        Self(value)
    }
}
impl ::std::fmt::Display for Day {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        self.0.fmt(f)
    }
}
impl ::std::str::FromStr for Day {
    type Err = <::chrono::naive::NaiveDate as ::std::str::FromStr>::Err;
    fn from_str(value: &str) -> ::std::result::Result<Self, Self::Err> {
        Ok(Self(value.parse()?))
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct DayForecast {
    pub day: ::chrono::naive::NaiveDate,
    pub number: Estimated,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct DaysGroup {
    pub analysis: AnalysisRef,
    pub days: ::std::vec::Vec<DayForecast>,
    pub title: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct DecisionAnswer {
    pub basis: ::std::vec::Vec<::std::string::String>,
    pub outcome: DecisionAnswerOutcome,
    pub recommendation_id: ::std::string::String,
    pub say: Say,
    pub verdict: DecisionAnswerVerdict,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum DecisionAnswerOutcome {
    #[serde(rename = "recorded")]
    Recorded,
    #[serde(rename = "already_recorded")]
    AlreadyRecorded,
}
impl ::std::fmt::Display for DecisionAnswerOutcome {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Recorded => f.write_str("recorded"),
            Self::AlreadyRecorded => f.write_str("already_recorded"),
        }
    }
}
impl ::std::str::FromStr for DecisionAnswerOutcome {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "recorded" => Ok(Self::Recorded),
            "already_recorded" => Ok(Self::AlreadyRecorded),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for DecisionAnswerOutcome {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DecisionAnswerOutcome {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum DecisionAnswerVerdict {
    #[serde(rename = "pending")]
    Pending,
    #[serde(rename = "approved")]
    Approved,
    #[serde(rename = "rejected")]
    Rejected,
}
impl ::std::fmt::Display for DecisionAnswerVerdict {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Pending => f.write_str("pending"),
            Self::Approved => f.write_str("approved"),
            Self::Rejected => f.write_str("rejected"),
        }
    }
}
impl ::std::str::FromStr for DecisionAnswerVerdict {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "pending" => Ok(Self::Pending),
            "approved" => Ok(Self::Approved),
            "rejected" => Ok(Self::Rejected),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for DecisionAnswerVerdict {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DecisionAnswerVerdict {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct DecisionRequest {
    #[serde(skip_serializing_if = "::std::option::Option::is_none")]
    pub as_of: ::std::option::Option<::chrono::naive::NaiveDate>,
    pub id: DecisionRequestId,
    #[serde(skip_serializing_if = "::std::option::Option::is_none")]
    pub note: ::std::option::Option<DecisionRequestNote>,
    pub verdict: DecisionRequestVerdict,
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct DecisionRequestId(::std::string::String);
impl ::std::ops::Deref for DecisionRequestId {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<DecisionRequestId> for ::std::string::String {
    fn from(value: DecisionRequestId) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for DecisionRequestId {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for DecisionRequestId {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 64usize {
            return Err("longer than 64 characters".into());
        }
        if value.chars().count() < 1usize {
            return Err("shorter than 1 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags("^[A-Za-z0-9-]{1,64}$", "u").unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^[A-Za-z0-9-]{1,64}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DecisionRequestId {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for DecisionRequestId {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct DecisionRequestNote(::std::string::String);
impl ::std::ops::Deref for DecisionRequestNote {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<DecisionRequestNote> for ::std::string::String {
    fn from(value: DecisionRequestNote) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for DecisionRequestNote {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for DecisionRequestNote {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 500usize {
            return Err("longer than 500 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags(
                    "^[^\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]*$",
                    "u",
                )
                .unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err(
                "doesn't match pattern \"^[^\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]*$\""
                    .into(),
            );
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DecisionRequestNote {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for DecisionRequestNote {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum DecisionRequestVerdict {
    #[serde(rename = "pending")]
    Pending,
    #[serde(rename = "approved")]
    Approved,
    #[serde(rename = "rejected")]
    Rejected,
}
impl ::std::fmt::Display for DecisionRequestVerdict {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Pending => f.write_str("pending"),
            Self::Approved => f.write_str("approved"),
            Self::Rejected => f.write_str("rejected"),
        }
    }
}
impl ::std::str::FromStr for DecisionRequestVerdict {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "pending" => Ok(Self::Pending),
            "approved" => Ok(Self::Approved),
            "rejected" => Ok(Self::Rejected),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for DecisionRequestVerdict {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DecisionRequestVerdict {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct DimensionHeader(::std::string::String);
impl ::std::ops::Deref for DimensionHeader {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<DimensionHeader> for ::std::string::String {
    fn from(value: DimensionHeader) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for DimensionHeader {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for DimensionHeader {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 200usize {
            return Err("longer than 200 characters".into());
        }
        if value.chars().count() < 1usize {
            return Err("shorter than 1 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> = ::std::sync::LazyLock::new(
            || {
                ::regress::Regex::with_flags(
                    "^[^\\u0000-\\u001f\\u007f-\\u009f]*[^\\u0000-\\u001f\\u007f-\\u009f\\u0020\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000][^\\u0000-\\u001f\\u007f-\\u009f]*$",
                    "u",
                )
                .unwrap()
            },
        );
        if PATTERN.find(value).is_none() {
            return Err(
                "doesn't match pattern \"^[^\\u0000-\\u001f\\u007f-\\u009f]*[^\\u0000-\\u001f\\u007f-\\u009f\\u0020\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000][^\\u0000-\\u001f\\u007f-\\u009f]*$\""
                    .into(),
            );
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DimensionHeader {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for DimensionHeader {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct DimensionName(::std::string::String);
impl ::std::ops::Deref for DimensionName {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<DimensionName> for ::std::string::String {
    fn from(value: DimensionName) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for DimensionName {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for DimensionName {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 40usize {
            return Err("longer than 40 characters".into());
        }
        if value.chars().count() < 1usize {
            return Err("shorter than 1 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags("^[A-Za-z0-9_]{1,40}$", "u").unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^[A-Za-z0-9_]{1,40}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for DimensionName {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for DimensionName {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Driver {
    pub name: ::std::string::String,
    pub part: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Effect {
    pub metric: EffectMetric,
    pub range: Range,
    pub say: Say,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum EffectMetric {
    #[serde(rename = "conversions")]
    Conversions,
    #[serde(rename = "clicks")]
    Clicks,
    #[serde(rename = "ctr")]
    Ctr,
    #[serde(rename = "cvr")]
    Cvr,
    #[serde(rename = "cpa")]
    Cpa,
}
impl ::std::fmt::Display for EffectMetric {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Conversions => f.write_str("conversions"),
            Self::Clicks => f.write_str("clicks"),
            Self::Ctr => f.write_str("ctr"),
            Self::Cvr => f.write_str("cvr"),
            Self::Cpa => f.write_str("cpa"),
        }
    }
}
impl ::std::str::FromStr for EffectMetric {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "conversions" => Ok(Self::Conversions),
            "clicks" => Ok(Self::Clicks),
            "ctr" => Ok(Self::Ctr),
            "cvr" => Ok(Self::Cvr),
            "cpa" => Ok(Self::Cpa),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for EffectMetric {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for EffectMetric {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Empty {
    pub reason: Reason,
    pub state: EmptyState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum EmptyState {
    #[serde(rename = "empty")]
    Empty,
}
impl ::std::fmt::Display for EmptyState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Empty => f.write_str("empty"),
        }
    }
}
impl ::std::str::FromStr for EmptyState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "empty" => Ok(Self::Empty),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for EmptyState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for EmptyState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeBriefPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: BriefPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeCampaignPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: CampaignPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeCapabilitiesPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: CapabilitiesPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeChangesPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: ChangesPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeComputing {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: Computing,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeDecisionAnswer {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: DecisionAnswer,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeEmpty {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: Empty,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeEventsPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: EventsPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeExplainPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: ExplainPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeFailed {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: Failed,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeFinishedJob {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: FinishedJob,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeHelloPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: HelloPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeHomePayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: HomePayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeJob {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: Job,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeJobsPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: JobsPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeRefusalPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: RefusalPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeRunPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: RunPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeSay {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: Say,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeSegmentsPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: SegmentsPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeStaleAnswer {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: StaleAnswer,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeTrackRecordPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: TrackRecordPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeUploadCommitted {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: UploadCommitted,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeUploadPreview {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: UploadPreview,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeUploadsPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: UploadsPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EnvelopeVersionPayload {
    pub as_of: ::chrono::naive::NaiveDate,
    pub command: ::std::string::String,
    pub contract: ::std::string::String,
    pub data: VersionPayload,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Estimated {
    pub estimate_id: ::std::string::String,
    pub flags: ::std::vec::Vec<EstimatedFlagsItem>,
    pub resolves_on: ::chrono::naive::NaiveDate,
    pub say: Say,
    pub so_far: f64,
    pub state: EstimatedState,
    pub value: Range,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum EstimatedFlagsItem {
    #[serde(rename = "thin")]
    Thin,
    #[serde(rename = "immature")]
    Immature,
    #[serde(rename = "uncalibrated")]
    Uncalibrated,
    #[serde(rename = "no_own_curve")]
    NoOwnCurve,
    #[serde(rename = "no_season_precedent")]
    NoSeasonPrecedent,
    #[serde(rename = "final")]
    Final,
}
impl ::std::fmt::Display for EstimatedFlagsItem {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Thin => f.write_str("thin"),
            Self::Immature => f.write_str("immature"),
            Self::Uncalibrated => f.write_str("uncalibrated"),
            Self::NoOwnCurve => f.write_str("no_own_curve"),
            Self::NoSeasonPrecedent => f.write_str("no_season_precedent"),
            Self::Final => f.write_str("final"),
        }
    }
}
impl ::std::str::FromStr for EstimatedFlagsItem {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "thin" => Ok(Self::Thin),
            "immature" => Ok(Self::Immature),
            "uncalibrated" => Ok(Self::Uncalibrated),
            "no_own_curve" => Ok(Self::NoOwnCurve),
            "no_season_precedent" => Ok(Self::NoSeasonPrecedent),
            "final" => Ok(Self::Final),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for EstimatedFlagsItem {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for EstimatedFlagsItem {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum EstimatedState {
    #[serde(rename = "estimated")]
    Estimated,
}
impl ::std::fmt::Display for EstimatedState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Estimated => f.write_str("estimated"),
        }
    }
}
impl ::std::str::FromStr for EstimatedState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "estimated" => Ok(Self::Estimated),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for EstimatedState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for EstimatedState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct EventsPayload {
    pub cursor: i64,
    pub events: ::std::vec::Vec<EventsPayloadEventsItem>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum EventsPayloadEventsItem {
    JobChanged(JobChanged),
    LedgerChanged(LedgerChanged),
}
impl ::std::convert::From<JobChanged> for EventsPayloadEventsItem {
    fn from(value: JobChanged) -> Self {
        Self::JobChanged(value)
    }
}
impl ::std::convert::From<LedgerChanged> for EventsPayloadEventsItem {
    fn from(value: LedgerChanged) -> Self {
        Self::LedgerChanged(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ExplainPayload {
    pub because: ::std::vec::Vec<Say>,
    pub caveats: ::std::vec::Vec<Say>,
    pub estimate_id: ::std::string::String,
    pub headline: Say,
    pub sources: ::std::vec::Vec<UploadRow>,
    pub track_record: ExplainPayloadTrackRecord,
    pub uploads: ::std::vec::Vec<::std::string::String>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum ExplainPayloadTrackRecord {
    NoRecord(NoRecord),
    Calibrated(Calibrated),
}
impl ::std::convert::From<NoRecord> for ExplainPayloadTrackRecord {
    fn from(value: NoRecord) -> Self {
        Self::NoRecord(value)
    }
}
impl ::std::convert::From<Calibrated> for ExplainPayloadTrackRecord {
    fn from(value: Calibrated) -> Self {
        Self::Calibrated(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Failed {
    pub job: Job,
    pub say: Say,
    pub state: FailedState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum FailedState {
    #[serde(rename = "failed")]
    Failed,
}
impl ::std::fmt::Display for FailedState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Failed => f.write_str("failed"),
        }
    }
}
impl ::std::str::FromStr for FailedState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "failed" => Ok(Self::Failed),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for FailedState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for FailedState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Figure {
    pub metric: FigureMetric,
    pub number: Estimated,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum FigureMetric {
    #[serde(rename = "conversions")]
    Conversions,
    #[serde(rename = "clicks")]
    Clicks,
    #[serde(rename = "ctr")]
    Ctr,
    #[serde(rename = "cvr")]
    Cvr,
    #[serde(rename = "cpa")]
    Cpa,
}
impl ::std::fmt::Display for FigureMetric {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Conversions => f.write_str("conversions"),
            Self::Clicks => f.write_str("clicks"),
            Self::Ctr => f.write_str("ctr"),
            Self::Cvr => f.write_str("cvr"),
            Self::Cpa => f.write_str("cpa"),
        }
    }
}
impl ::std::str::FromStr for FigureMetric {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "conversions" => Ok(Self::Conversions),
            "clicks" => Ok(Self::Clicks),
            "ctr" => Ok(Self::Ctr),
            "cvr" => Ok(Self::Cvr),
            "cpa" => Ok(Self::Cpa),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for FigureMetric {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for FigureMetric {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct FinishedJob {
    pub id: ::std::string::String,
    pub kind: FinishedJobKind,
    pub result: FinishedJobResult,
    pub say: Say,
    pub state: FinishedJobState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum FinishedJobKind {
    #[serde(rename = "commit_upload")]
    CommitUpload,
    #[serde(rename = "decide")]
    Decide,
    #[serde(rename = "recompute")]
    Recompute,
}
impl ::std::fmt::Display for FinishedJobKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::CommitUpload => f.write_str("commit_upload"),
            Self::Decide => f.write_str("decide"),
            Self::Recompute => f.write_str("recompute"),
        }
    }
}
impl ::std::str::FromStr for FinishedJobKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "commit_upload" => Ok(Self::CommitUpload),
            "decide" => Ok(Self::Decide),
            "recompute" => Ok(Self::Recompute),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for FinishedJobKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for FinishedJobKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum FinishedJobResult {
    DecisionAnswer(EnvelopeDecisionAnswer),
    UploadCommitted(EnvelopeUploadCommitted),
    RunPayload(EnvelopeRunPayload),
    BriefPayload(EnvelopeBriefPayload),
    ChangesPayload(EnvelopeChangesPayload),
    TrackRecordPayload(EnvelopeTrackRecordPayload),
    CapabilitiesPayload(EnvelopeCapabilitiesPayload),
    HomePayload(EnvelopeHomePayload),
    CampaignPayload(EnvelopeCampaignPayload),
    SegmentsPayload(EnvelopeSegmentsPayload),
}
impl ::std::convert::From<EnvelopeDecisionAnswer> for FinishedJobResult {
    fn from(value: EnvelopeDecisionAnswer) -> Self {
        Self::DecisionAnswer(value)
    }
}
impl ::std::convert::From<EnvelopeUploadCommitted> for FinishedJobResult {
    fn from(value: EnvelopeUploadCommitted) -> Self {
        Self::UploadCommitted(value)
    }
}
impl ::std::convert::From<EnvelopeRunPayload> for FinishedJobResult {
    fn from(value: EnvelopeRunPayload) -> Self {
        Self::RunPayload(value)
    }
}
impl ::std::convert::From<EnvelopeBriefPayload> for FinishedJobResult {
    fn from(value: EnvelopeBriefPayload) -> Self {
        Self::BriefPayload(value)
    }
}
impl ::std::convert::From<EnvelopeChangesPayload> for FinishedJobResult {
    fn from(value: EnvelopeChangesPayload) -> Self {
        Self::ChangesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeTrackRecordPayload> for FinishedJobResult {
    fn from(value: EnvelopeTrackRecordPayload) -> Self {
        Self::TrackRecordPayload(value)
    }
}
impl ::std::convert::From<EnvelopeCapabilitiesPayload> for FinishedJobResult {
    fn from(value: EnvelopeCapabilitiesPayload) -> Self {
        Self::CapabilitiesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeHomePayload> for FinishedJobResult {
    fn from(value: EnvelopeHomePayload) -> Self {
        Self::HomePayload(value)
    }
}
impl ::std::convert::From<EnvelopeCampaignPayload> for FinishedJobResult {
    fn from(value: EnvelopeCampaignPayload) -> Self {
        Self::CampaignPayload(value)
    }
}
impl ::std::convert::From<EnvelopeSegmentsPayload> for FinishedJobResult {
    fn from(value: EnvelopeSegmentsPayload) -> Self {
        Self::SegmentsPayload(value)
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum FinishedJobState {
    #[serde(rename = "queued")]
    Queued,
    #[serde(rename = "running")]
    Running,
    #[serde(rename = "done")]
    Done,
    #[serde(rename = "failed")]
    Failed,
}
impl ::std::fmt::Display for FinishedJobState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Queued => f.write_str("queued"),
            Self::Running => f.write_str("running"),
            Self::Done => f.write_str("done"),
            Self::Failed => f.write_str("failed"),
        }
    }
}
impl ::std::str::FromStr for FinishedJobState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "queued" => Ok(Self::Queued),
            "running" => Ok(Self::Running),
            "done" => Ok(Self::Done),
            "failed" => Ok(Self::Failed),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for FinishedJobState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for FinishedJobState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct FollowUp {
    pub favoured: Settled,
    pub held: bool,
    pub other: Settled,
    pub recommendation_id: ::std::string::String,
    pub say: Say,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ForecastClaim {
    pub kind: ForecastClaimKind,
    pub metric: ForecastClaimMetric,
    pub number: ForecastClaimNumber,
    pub segment: SegmentRef,
    pub subject: Subject,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ForecastClaimKind {
    #[serde(rename = "forecast")]
    Forecast,
}
impl ::std::fmt::Display for ForecastClaimKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Forecast => f.write_str("forecast"),
        }
    }
}
impl ::std::str::FromStr for ForecastClaimKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "forecast" => Ok(Self::Forecast),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ForecastClaimKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ForecastClaimKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ForecastClaimMetric {
    #[serde(rename = "conversions")]
    Conversions,
    #[serde(rename = "clicks")]
    Clicks,
    #[serde(rename = "ctr")]
    Ctr,
    #[serde(rename = "cvr")]
    Cvr,
    #[serde(rename = "cpa")]
    Cpa,
}
impl ::std::fmt::Display for ForecastClaimMetric {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Conversions => f.write_str("conversions"),
            Self::Clicks => f.write_str("clicks"),
            Self::Ctr => f.write_str("ctr"),
            Self::Cvr => f.write_str("cvr"),
            Self::Cpa => f.write_str("cpa"),
        }
    }
}
impl ::std::str::FromStr for ForecastClaimMetric {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "conversions" => Ok(Self::Conversions),
            "clicks" => Ok(Self::Clicks),
            "ctr" => Ok(Self::Ctr),
            "cvr" => Ok(Self::Cvr),
            "cpa" => Ok(Self::Cpa),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ForecastClaimMetric {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ForecastClaimMetric {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum ForecastClaimNumber {
    Estimated(Estimated),
    Settled(Settled),
    Unavailable(Unavailable),
}
impl ::std::convert::From<Estimated> for ForecastClaimNumber {
    fn from(value: Estimated) -> Self {
        Self::Estimated(value)
    }
}
impl ::std::convert::From<Settled> for ForecastClaimNumber {
    fn from(value: Settled) -> Self {
        Self::Settled(value)
    }
}
impl ::std::convert::From<Unavailable> for ForecastClaimNumber {
    fn from(value: Unavailable) -> Self {
        Self::Unavailable(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct HelloPayload {
    pub contract: ::std::string::String,
    pub engine: ::std::string::String,
    pub service_id: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct HomePayload {
    pub campaigns: ::std::vec::Vec<CampaignRow>,
    pub total: i64,
    pub unavailable: ::std::vec::Vec<UnavailableGroup>,
    pub waiting: i64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Honesty {
    pub code: HonestyCode,
    pub say: Say,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum HonestyCode {
    #[serde(rename = "about_right")]
    AboutRight,
    #[serde(rename = "too_wide")]
    TooWide,
    #[serde(rename = "too_narrow")]
    TooNarrow,
    #[serde(rename = "too_few_to_judge")]
    TooFewToJudge,
}
impl ::std::fmt::Display for HonestyCode {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::AboutRight => f.write_str("about_right"),
            Self::TooWide => f.write_str("too_wide"),
            Self::TooNarrow => f.write_str("too_narrow"),
            Self::TooFewToJudge => f.write_str("too_few_to_judge"),
        }
    }
}
impl ::std::str::FromStr for HonestyCode {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "about_right" => Ok(Self::AboutRight),
            "too_wide" => Ok(Self::TooWide),
            "too_narrow" => Ok(Self::TooNarrow),
            "too_few_to_judge" => Ok(Self::TooFewToJudge),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for HonestyCode {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for HonestyCode {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct InRange {
    pub corrected: f64,
    pub hi: f64,
    pub lo: f64,
    pub raw: f64,
    pub target: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Issue {
    pub code: IssueCode,
    pub count: i64,
    pub detail: ::std::string::String,
    pub overridable: bool,
    pub severity: IssueSeverity,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum IssueCode {
    #[serde(rename = "unmapped_breakdown")]
    UnmappedBreakdown,
    #[serde(rename = "unparsed_numbers")]
    UnparsedNumbers,
    #[serde(rename = "unknown_headers")]
    UnknownHeaders,
    #[serde(rename = "dropped_rows")]
    DroppedRows,
    #[serde(rename = "impossible_counts")]
    ImpossibleCounts,
    #[serde(rename = "date_gaps")]
    DateGaps,
    #[serde(rename = "mixed_currency")]
    MixedCurrency,
    #[serde(rename = "cut_mismatch")]
    CutMismatch,
    #[serde(rename = "restated_down")]
    RestatedDown,
    #[serde(rename = "backfill_drift")]
    BackfillDrift,
    #[serde(rename = "measure_lost")]
    MeasureLost,
    #[serde(rename = "negative_spend")]
    NegativeSpend,
    #[serde(rename = "future_rows")]
    FutureRows,
    #[serde(rename = "overlaps_upload")]
    OverlapsUpload,
}
impl ::std::fmt::Display for IssueCode {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::UnmappedBreakdown => f.write_str("unmapped_breakdown"),
            Self::UnparsedNumbers => f.write_str("unparsed_numbers"),
            Self::UnknownHeaders => f.write_str("unknown_headers"),
            Self::DroppedRows => f.write_str("dropped_rows"),
            Self::ImpossibleCounts => f.write_str("impossible_counts"),
            Self::DateGaps => f.write_str("date_gaps"),
            Self::MixedCurrency => f.write_str("mixed_currency"),
            Self::CutMismatch => f.write_str("cut_mismatch"),
            Self::RestatedDown => f.write_str("restated_down"),
            Self::BackfillDrift => f.write_str("backfill_drift"),
            Self::MeasureLost => f.write_str("measure_lost"),
            Self::NegativeSpend => f.write_str("negative_spend"),
            Self::FutureRows => f.write_str("future_rows"),
            Self::OverlapsUpload => f.write_str("overlaps_upload"),
        }
    }
}
impl ::std::str::FromStr for IssueCode {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "unmapped_breakdown" => Ok(Self::UnmappedBreakdown),
            "unparsed_numbers" => Ok(Self::UnparsedNumbers),
            "unknown_headers" => Ok(Self::UnknownHeaders),
            "dropped_rows" => Ok(Self::DroppedRows),
            "impossible_counts" => Ok(Self::ImpossibleCounts),
            "date_gaps" => Ok(Self::DateGaps),
            "mixed_currency" => Ok(Self::MixedCurrency),
            "cut_mismatch" => Ok(Self::CutMismatch),
            "restated_down" => Ok(Self::RestatedDown),
            "backfill_drift" => Ok(Self::BackfillDrift),
            "measure_lost" => Ok(Self::MeasureLost),
            "negative_spend" => Ok(Self::NegativeSpend),
            "future_rows" => Ok(Self::FutureRows),
            "overlaps_upload" => Ok(Self::OverlapsUpload),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for IssueCode {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for IssueCode {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum IssueSeverity {
    #[serde(rename = "block")]
    Block,
    #[serde(rename = "warn")]
    Warn,
    #[serde(rename = "info")]
    Info,
}
impl ::std::fmt::Display for IssueSeverity {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Block => f.write_str("block"),
            Self::Warn => f.write_str("warn"),
            Self::Info => f.write_str("info"),
        }
    }
}
impl ::std::str::FromStr for IssueSeverity {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "block" => Ok(Self::Block),
            "warn" => Ok(Self::Warn),
            "info" => Ok(Self::Info),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for IssueSeverity {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for IssueSeverity {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Job {
    pub id: ::std::string::String,
    pub kind: JobKind,
    pub say: Say,
    pub state: JobState,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct JobChanged {
    pub id: i64,
    pub job: Job,
    pub kind: JobChangedKind,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum JobChangedKind {
    #[serde(rename = "job_changed")]
    JobChanged,
}
impl ::std::fmt::Display for JobChangedKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::JobChanged => f.write_str("job_changed"),
        }
    }
}
impl ::std::str::FromStr for JobChangedKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "job_changed" => Ok(Self::JobChanged),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for JobChangedKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for JobChangedKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum JobKind {
    #[serde(rename = "commit_upload")]
    CommitUpload,
    #[serde(rename = "decide")]
    Decide,
    #[serde(rename = "recompute")]
    Recompute,
}
impl ::std::fmt::Display for JobKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::CommitUpload => f.write_str("commit_upload"),
            Self::Decide => f.write_str("decide"),
            Self::Recompute => f.write_str("recompute"),
        }
    }
}
impl ::std::str::FromStr for JobKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "commit_upload" => Ok(Self::CommitUpload),
            "decide" => Ok(Self::Decide),
            "recompute" => Ok(Self::Recompute),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for JobKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for JobKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum JobState {
    #[serde(rename = "queued")]
    Queued,
    #[serde(rename = "running")]
    Running,
    #[serde(rename = "done")]
    Done,
    #[serde(rename = "failed")]
    Failed,
}
impl ::std::fmt::Display for JobState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Queued => f.write_str("queued"),
            Self::Running => f.write_str("running"),
            Self::Done => f.write_str("done"),
            Self::Failed => f.write_str("failed"),
        }
    }
}
impl ::std::str::FromStr for JobState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "queued" => Ok(Self::Queued),
            "running" => Ok(Self::Running),
            "done" => Ok(Self::Done),
            "failed" => Ok(Self::Failed),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for JobState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for JobState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct JobsPayload {
    pub jobs: ::std::vec::Vec<Job>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct LedgerChanged {
    pub id: i64,
    pub kind: LedgerChangedKind,
    pub reason: LedgerChangedReason,
    pub revision: i64,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum LedgerChangedKind {
    #[serde(rename = "ledger_changed")]
    LedgerChanged,
}
impl ::std::fmt::Display for LedgerChangedKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::LedgerChanged => f.write_str("ledger_changed"),
        }
    }
}
impl ::std::str::FromStr for LedgerChangedKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "ledger_changed" => Ok(Self::LedgerChanged),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for LedgerChangedKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for LedgerChangedKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum LedgerChangedReason {
    #[serde(rename = "upload")]
    Upload,
    #[serde(rename = "decision")]
    Decision,
    #[serde(rename = "recompute")]
    Recompute,
}
impl ::std::fmt::Display for LedgerChangedReason {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Upload => f.write_str("upload"),
            Self::Decision => f.write_str("decision"),
            Self::Recompute => f.write_str("recompute"),
        }
    }
}
impl ::std::str::FromStr for LedgerChangedReason {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "upload" => Ok(Self::Upload),
            "decision" => Ok(Self::Decision),
            "recompute" => Ok(Self::Recompute),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for LedgerChangedReason {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for LedgerChangedReason {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(transparent)]
pub struct Limit(pub ::std::num::NonZeroU64);
impl ::std::ops::Deref for Limit {
    type Target = ::std::num::NonZeroU64;
    fn deref(&self) -> &::std::num::NonZeroU64 {
        &self.0
    }
}
impl ::std::convert::From<Limit> for ::std::num::NonZeroU64 {
    fn from(value: Limit) -> Self {
        value.0
    }
}
impl ::std::convert::From<::std::num::NonZeroU64> for Limit {
    fn from(value: ::std::num::NonZeroU64) -> Self {
        Self(value)
    }
}
impl ::std::fmt::Display for Limit {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        self.0.fmt(f)
    }
}
impl ::std::str::FromStr for Limit {
    type Err = <::std::num::NonZeroU64 as ::std::str::FromStr>::Err;
    fn from_str(value: &str) -> ::std::result::Result<Self, Self::Err> {
        Ok(Self(value.parse()?))
    }
}
#[derive(
    ::serde::Deserialize, ::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd,
)]
#[serde(transparent)]
pub struct LocalFile(pub ::std::string::String);
impl ::std::ops::Deref for LocalFile {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<LocalFile> for ::std::string::String {
    fn from(value: LocalFile) -> Self {
        value.0
    }
}
impl ::std::convert::From<::std::string::String> for LocalFile {
    fn from(value: ::std::string::String) -> Self {
        Self(value)
    }
}
impl ::std::fmt::Display for LocalFile {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        self.0.fmt(f)
    }
}
impl ::std::str::FromStr for LocalFile {
    type Err = ::std::convert::Infallible;
    fn from_str(value: &str) -> ::std::result::Result<Self, Self::Err> {
        Ok(Self(value.to_string()))
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct MatchedField {
    pub field: ::std::string::String,
    pub header: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct MedianError {
    pub baselines: ::std::collections::HashMap<::std::string::String, f64>,
    pub corrected: f64,
    pub raw: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct NextStep {
    pub command: ::std::string::String,
    pub label: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct NoRecord {
    pub state: NoRecordState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum NoRecordState {
    #[serde(rename = "none")]
    None,
}
impl ::std::fmt::Display for NoRecordState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::None => f.write_str("none"),
        }
    }
}
impl ::std::str::FromStr for NoRecordState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "none" => Ok(Self::None),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for NoRecordState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for NoRecordState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Noise {
    pub model: NoiseModel,
    pub relative_range: f64,
    pub z: f64,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum NoiseModel {
    #[serde(rename = "week")]
    Week,
    #[serde(rename = "day")]
    Day,
}
impl ::std::fmt::Display for NoiseModel {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Week => f.write_str("week"),
            Self::Day => f.write_str("day"),
        }
    }
}
impl ::std::str::FromStr for NoiseModel {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "week" => Ok(Self::Week),
            "day" => Ok(Self::Day),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for NoiseModel {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for NoiseModel {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct Note(::std::string::String);
impl ::std::ops::Deref for Note {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<Note> for ::std::string::String {
    fn from(value: Note) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for Note {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for Note {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 500usize {
            return Err("longer than 500 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags(
                    "^[^\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]*$",
                    "u",
                )
                .unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err(
                "doesn't match pattern \"^[^\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]*$\""
                    .into(),
            );
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for Note {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for Note {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct NothingScored {
    pub kind: NothingScoredKind,
    pub say: Say,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum NothingScoredKind {
    #[serde(rename = "nothing_scored")]
    NothingScored,
}
impl ::std::fmt::Display for NothingScoredKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::NothingScored => f.write_str("nothing_scored"),
        }
    }
}
impl ::std::str::FromStr for NothingScoredKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "nothing_scored" => Ok(Self::NothingScored),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for NothingScoredKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for NothingScoredKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(transparent)]
pub struct Offset(pub i64);
impl ::std::ops::Deref for Offset {
    type Target = i64;
    fn deref(&self) -> &i64 {
        &self.0
    }
}
impl ::std::convert::From<Offset> for i64 {
    fn from(value: Offset) -> Self {
        value.0
    }
}
impl ::std::convert::From<i64> for Offset {
    fn from(value: i64) -> Self {
        Self(value)
    }
}
impl ::std::fmt::Display for Offset {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        self.0.fmt(f)
    }
}
impl ::std::str::FromStr for Offset {
    type Err = <i64 as ::std::str::FromStr>::Err;
    fn from_str(value: &str) -> ::std::result::Result<Self, Self::Err> {
        Ok(Self(value.parse()?))
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Pick {
    pub confidence: Confidence,
    pub effect: Effect,
    pub favoured: PickSide,
    pub other: PickSide,
    pub recommendation_id: ::std::string::String,
    pub say: Say,
    pub verdict: PickVerdict,
    pub volume: Volume,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct PickSide {
    pub estimate_id: ::std::string::String,
    pub segment: SegmentRef,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum PickVerdict {
    #[serde(rename = "pending")]
    Pending,
    #[serde(rename = "approved")]
    Approved,
    #[serde(rename = "rejected")]
    Rejected,
}
impl ::std::fmt::Display for PickVerdict {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Pending => f.write_str("pending"),
            Self::Approved => f.write_str("approved"),
            Self::Rejected => f.write_str("rejected"),
        }
    }
}
impl ::std::str::FromStr for PickVerdict {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "pending" => Ok(Self::Pending),
            "approved" => Ok(Self::Approved),
            "rejected" => Ok(Self::Rejected),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for PickVerdict {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for PickVerdict {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct PlatformChoice {
    pub key: ::std::string::String,
    pub name: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Range {
    pub hi: f64,
    pub level: f64,
    pub lo: f64,
    pub point: f64,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct RankedClaim {
    pub estimate_id: ::std::string::String,
    pub flags: ::std::vec::Vec<RankedClaimFlagsItem>,
    pub kind: RankedClaimKind,
    pub metric: RankedClaimMetric,
    pub rank: i64,
    pub say: Say,
    pub segment: SegmentRef,
    pub subject: Subject,
    pub value: Range,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum RankedClaimFlagsItem {
    #[serde(rename = "thin")]
    Thin,
    #[serde(rename = "immature")]
    Immature,
    #[serde(rename = "uncalibrated")]
    Uncalibrated,
    #[serde(rename = "no_own_curve")]
    NoOwnCurve,
    #[serde(rename = "no_season_precedent")]
    NoSeasonPrecedent,
    #[serde(rename = "final")]
    Final,
}
impl ::std::fmt::Display for RankedClaimFlagsItem {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Thin => f.write_str("thin"),
            Self::Immature => f.write_str("immature"),
            Self::Uncalibrated => f.write_str("uncalibrated"),
            Self::NoOwnCurve => f.write_str("no_own_curve"),
            Self::NoSeasonPrecedent => f.write_str("no_season_precedent"),
            Self::Final => f.write_str("final"),
        }
    }
}
impl ::std::str::FromStr for RankedClaimFlagsItem {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "thin" => Ok(Self::Thin),
            "immature" => Ok(Self::Immature),
            "uncalibrated" => Ok(Self::Uncalibrated),
            "no_own_curve" => Ok(Self::NoOwnCurve),
            "no_season_precedent" => Ok(Self::NoSeasonPrecedent),
            "final" => Ok(Self::Final),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for RankedClaimFlagsItem {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RankedClaimFlagsItem {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum RankedClaimKind {
    #[serde(rename = "ranked")]
    Ranked,
}
impl ::std::fmt::Display for RankedClaimKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Ranked => f.write_str("ranked"),
        }
    }
}
impl ::std::str::FromStr for RankedClaimKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "ranked" => Ok(Self::Ranked),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for RankedClaimKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RankedClaimKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum RankedClaimMetric {
    #[serde(rename = "conversions")]
    Conversions,
    #[serde(rename = "clicks")]
    Clicks,
    #[serde(rename = "ctr")]
    Ctr,
    #[serde(rename = "cvr")]
    Cvr,
    #[serde(rename = "cpa")]
    Cpa,
}
impl ::std::fmt::Display for RankedClaimMetric {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Conversions => f.write_str("conversions"),
            Self::Clicks => f.write_str("clicks"),
            Self::Ctr => f.write_str("ctr"),
            Self::Cvr => f.write_str("cvr"),
            Self::Cpa => f.write_str("cpa"),
        }
    }
}
impl ::std::str::FromStr for RankedClaimMetric {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "conversions" => Ok(Self::Conversions),
            "clicks" => Ok(Self::Clicks),
            "ctr" => Ok(Self::Ctr),
            "cvr" => Ok(Self::Cvr),
            "cpa" => Ok(Self::Cpa),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for RankedClaimMetric {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RankedClaimMetric {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Reason {
    pub code: ReasonCode,
    pub next_steps: ::std::vec::Vec<NextStep>,
    pub reminders: ::std::vec::Vec<Reminder>,
    pub say: Say,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ReasonCode {
    #[serde(rename = "no_cut")]
    NoCut,
    #[serde(rename = "missing_column")]
    MissingColumn,
    #[serde(rename = "needs_segment")]
    NeedsSegment,
    #[serde(rename = "too_few_segments")]
    TooFewSegments,
    #[serde(rename = "too_few_events")]
    TooFewEvents,
    #[serde(rename = "too_few_days")]
    TooFewDays,
    #[serde(rename = "single_upload")]
    SingleUpload,
    #[serde(rename = "needs_restated_history")]
    NeedsRestatedHistory,
    #[serde(rename = "metric_substituted")]
    MetricSubstituted,
    #[serde(rename = "no_uploads")]
    NoUploads,
    #[serde(rename = "all_retracted")]
    AllRetracted,
}
impl ::std::fmt::Display for ReasonCode {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::NoCut => f.write_str("no_cut"),
            Self::MissingColumn => f.write_str("missing_column"),
            Self::NeedsSegment => f.write_str("needs_segment"),
            Self::TooFewSegments => f.write_str("too_few_segments"),
            Self::TooFewEvents => f.write_str("too_few_events"),
            Self::TooFewDays => f.write_str("too_few_days"),
            Self::SingleUpload => f.write_str("single_upload"),
            Self::NeedsRestatedHistory => f.write_str("needs_restated_history"),
            Self::MetricSubstituted => f.write_str("metric_substituted"),
            Self::NoUploads => f.write_str("no_uploads"),
            Self::AllRetracted => f.write_str("all_retracted"),
        }
    }
}
impl ::std::str::FromStr for ReasonCode {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "no_cut" => Ok(Self::NoCut),
            "missing_column" => Ok(Self::MissingColumn),
            "needs_segment" => Ok(Self::NeedsSegment),
            "too_few_segments" => Ok(Self::TooFewSegments),
            "too_few_events" => Ok(Self::TooFewEvents),
            "too_few_days" => Ok(Self::TooFewDays),
            "single_upload" => Ok(Self::SingleUpload),
            "needs_restated_history" => Ok(Self::NeedsRestatedHistory),
            "metric_substituted" => Ok(Self::MetricSubstituted),
            "no_uploads" => Ok(Self::NoUploads),
            "all_retracted" => Ok(Self::AllRetracted),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ReasonCode {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ReasonCode {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Rec {
    pub basis: ::std::vec::Vec<::std::string::String>,
    pub recommendation_id: ::std::string::String,
    pub say: Say,
    pub verdict: RecVerdict,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum RecVerdict {
    #[serde(rename = "pending")]
    Pending,
    #[serde(rename = "approved")]
    Approved,
    #[serde(rename = "rejected")]
    Rejected,
}
impl ::std::fmt::Display for RecVerdict {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Pending => f.write_str("pending"),
            Self::Approved => f.write_str("approved"),
            Self::Rejected => f.write_str("rejected"),
        }
    }
}
impl ::std::str::FromStr for RecVerdict {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "pending" => Ok(Self::Pending),
            "approved" => Ok(Self::Approved),
            "rejected" => Ok(Self::Rejected),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for RecVerdict {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RecVerdict {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct RecommendationId(::std::string::String);
impl ::std::ops::Deref for RecommendationId {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<RecommendationId> for ::std::string::String {
    fn from(value: RecommendationId) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for RecommendationId {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for RecommendationId {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 64usize {
            return Err("longer than 64 characters".into());
        }
        if value.chars().count() < 1usize {
            return Err("shorter than 1 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags("^[A-Za-z0-9-]{1,64}$", "u").unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^[A-Za-z0-9-]{1,64}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RecommendationId {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for RecommendationId {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct RefusalPayload {
    pub code: ::std::string::String,
    pub field: ::std::string::String,
    pub kind: Code,
    pub next_steps: ::std::vec::Vec<NextStep>,
    pub text: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Reminder {
    pub on: ::chrono::naive::NaiveDate,
    pub say: Say,
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct RouteId(::std::string::String);
impl ::std::ops::Deref for RouteId {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<RouteId> for ::std::string::String {
    fn from(value: RouteId) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for RouteId {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for RouteId {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 128usize {
            return Err("longer than 128 characters".into());
        }
        if value.chars().count() < 1usize {
            return Err("shorter than 1 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags("^(?!\\.+$)[A-Za-z0-9._:~-]{1,128}$", "u").unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^(?!\\.+$)[A-Za-z0-9._:~-]{1,128}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for RouteId {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for RouteId {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct RunPayload {
    pub groups: ::std::vec::Vec<RunPayloadGroupsItem>,
    pub newly_logged: i64,
    pub quality: ::std::vec::Vec<Issue>,
    pub recommendations: ::std::vec::Vec<Rec>,
    pub totals: ::std::vec::Vec<ForecastClaim>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum RunPayloadGroupsItem {
    AvailableGroup(AvailableGroup),
    UnavailableGroup(UnavailableGroup),
}
impl ::std::convert::From<AvailableGroup> for RunPayloadGroupsItem {
    fn from(value: AvailableGroup) -> Self {
        Self::AvailableGroup(value)
    }
}
impl ::std::convert::From<UnavailableGroup> for RunPayloadGroupsItem {
    fn from(value: UnavailableGroup) -> Self {
        Self::UnavailableGroup(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Say {
    pub code: ::std::string::String,
    pub text: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ScopeRef {
    pub breakdown: ::std::string::String,
    pub level: ScopeRefLevel,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ScopeRefLevel {
    #[serde(rename = "campaign")]
    Campaign,
    #[serde(rename = "ad")]
    Ad,
}
impl ::std::fmt::Display for ScopeRefLevel {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Campaign => f.write_str("campaign"),
            Self::Ad => f.write_str("ad"),
        }
    }
}
impl ::std::str::FromStr for ScopeRefLevel {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "campaign" => Ok(Self::Campaign),
            "ad" => Ok(Self::Ad),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ScopeRefLevel {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ScopeRefLevel {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Scored {
    pub kind: ScoredKind,
    pub rows: ::std::vec::Vec<TrackRecordRow>,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ScoredKind {
    #[serde(rename = "scored")]
    Scored,
}
impl ::std::fmt::Display for ScoredKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Scored => f.write_str("scored"),
        }
    }
}
impl ::std::str::FromStr for ScoredKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "scored" => Ok(Self::Scored),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ScoredKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ScoredKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct SegmentCut {
    pub analysis: AnalysisRef,
    pub breakdown: ::std::string::String,
    pub lead: SegmentCutLead,
    pub metric: SegmentCutMetric,
    pub ranked: ::std::vec::Vec<RankedClaim>,
    pub title: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum SegmentCutLead {
    Clear(Clear),
    Unclear(Unclear),
}
impl ::std::convert::From<Clear> for SegmentCutLead {
    fn from(value: Clear) -> Self {
        Self::Clear(value)
    }
}
impl ::std::convert::From<Unclear> for SegmentCutLead {
    fn from(value: Unclear) -> Self {
        Self::Unclear(value)
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum SegmentCutMetric {
    #[serde(rename = "conversions")]
    Conversions,
    #[serde(rename = "clicks")]
    Clicks,
    #[serde(rename = "ctr")]
    Ctr,
    #[serde(rename = "cvr")]
    Cvr,
    #[serde(rename = "cpa")]
    Cpa,
}
impl ::std::fmt::Display for SegmentCutMetric {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Conversions => f.write_str("conversions"),
            Self::Clicks => f.write_str("clicks"),
            Self::Ctr => f.write_str("ctr"),
            Self::Cvr => f.write_str("cvr"),
            Self::Cpa => f.write_str("cpa"),
        }
    }
}
impl ::std::str::FromStr for SegmentCutMetric {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "conversions" => Ok(Self::Conversions),
            "clicks" => Ok(Self::Clicks),
            "ctr" => Ok(Self::Ctr),
            "cvr" => Ok(Self::Cvr),
            "cpa" => Ok(Self::Cpa),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for SegmentCutMetric {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for SegmentCutMetric {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct SegmentRef {
    pub breakdown: ::std::string::String,
    pub values: ::std::vec::Vec<::std::string::String>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct SegmentsPayload {
    pub cuts: ::std::vec::Vec<SegmentCut>,
    pub subject: Subject,
    pub unavailable: ::std::vec::Vec<UnavailableGroup>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Settled {
    pub actual: f64,
    pub estimate_id: ::std::string::String,
    pub in_range: bool,
    pub resolved_on: ::chrono::naive::NaiveDate,
    pub say: Say,
    pub state: SettledState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum SettledState {
    #[serde(rename = "settled")]
    Settled,
}
impl ::std::fmt::Display for SettledState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Settled => f.write_str("settled"),
        }
    }
}
impl ::std::str::FromStr for SettledState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "settled" => Ok(Self::Settled),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for SettledState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for SettledState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct ShiftChange {
    pub call: ShiftChangeCall,
    pub estimate_id: ::std::string::String,
    pub headline: Say,
    pub noise: Noise,
    pub path: ::std::vec::Vec<Say>,
    pub subject: Subject,
    pub totals: ChangeTotals,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum ShiftChangeCall {
    #[serde(rename = "shift")]
    Shift,
}
impl ::std::fmt::Display for ShiftChangeCall {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Shift => f.write_str("shift"),
        }
    }
}
impl ::std::str::FromStr for ShiftChangeCall {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "shift" => Ok(Self::Shift),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for ShiftChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for ShiftChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct StaleAnswer {
    pub answer: StaleAnswerAnswer,
    pub job: Job,
    pub state: StaleAnswerState,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum StaleAnswerAnswer {
    RunPayload(EnvelopeRunPayload),
    CapabilitiesPayload(EnvelopeCapabilitiesPayload),
    BriefPayload(EnvelopeBriefPayload),
    ChangesPayload(EnvelopeChangesPayload),
    TrackRecordPayload(EnvelopeTrackRecordPayload),
    HomePayload(EnvelopeHomePayload),
    CampaignPayload(EnvelopeCampaignPayload),
    SegmentsPayload(EnvelopeSegmentsPayload),
}
impl ::std::convert::From<EnvelopeRunPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeRunPayload) -> Self {
        Self::RunPayload(value)
    }
}
impl ::std::convert::From<EnvelopeCapabilitiesPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeCapabilitiesPayload) -> Self {
        Self::CapabilitiesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeBriefPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeBriefPayload) -> Self {
        Self::BriefPayload(value)
    }
}
impl ::std::convert::From<EnvelopeChangesPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeChangesPayload) -> Self {
        Self::ChangesPayload(value)
    }
}
impl ::std::convert::From<EnvelopeTrackRecordPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeTrackRecordPayload) -> Self {
        Self::TrackRecordPayload(value)
    }
}
impl ::std::convert::From<EnvelopeHomePayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeHomePayload) -> Self {
        Self::HomePayload(value)
    }
}
impl ::std::convert::From<EnvelopeCampaignPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeCampaignPayload) -> Self {
        Self::CampaignPayload(value)
    }
}
impl ::std::convert::From<EnvelopeSegmentsPayload> for StaleAnswerAnswer {
    fn from(value: EnvelopeSegmentsPayload) -> Self {
        Self::SegmentsPayload(value)
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum StaleAnswerState {
    #[serde(rename = "stale")]
    Stale,
}
impl ::std::fmt::Display for StaleAnswerState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Stale => f.write_str("stale"),
        }
    }
}
impl ::std::str::FromStr for StaleAnswerState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "stale" => Ok(Self::Stale),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for StaleAnswerState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for StaleAnswerState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct SteadyChange {
    pub call: SteadyChangeCall,
    pub estimate_id: ::std::string::String,
    pub headline: Say,
    pub noise: Noise,
    pub path: ::std::vec::Vec<Say>,
    pub subject: Subject,
    pub totals: ChangeTotals,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum SteadyChangeCall {
    #[serde(rename = "steady")]
    Steady,
}
impl ::std::fmt::Display for SteadyChangeCall {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Steady => f.write_str("steady"),
        }
    }
}
impl ::std::str::FromStr for SteadyChangeCall {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "steady" => Ok(Self::Steady),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for SteadyChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for SteadyChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Subject {
    pub account_key: ::std::string::String,
    pub key: ::std::string::String,
    pub level: SubjectLevel,
    pub name: ::std::string::String,
    pub platform: ::std::string::String,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum SubjectLevel {
    #[serde(rename = "campaign")]
    Campaign,
    #[serde(rename = "ad")]
    Ad,
}
impl ::std::fmt::Display for SubjectLevel {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Campaign => f.write_str("campaign"),
            Self::Ad => f.write_str("ad"),
        }
    }
}
impl ::std::str::FromStr for SubjectLevel {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "campaign" => Ok(Self::Campaign),
            "ad" => Ok(Self::Ad),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for SubjectLevel {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for SubjectLevel {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Supported {
    pub state: SupportedState,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum SupportedState {
    #[serde(rename = "supported")]
    Supported,
}
impl ::std::fmt::Display for SupportedState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Supported => f.write_str("supported"),
        }
    }
}
impl ::std::str::FromStr for SupportedState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "supported" => Ok(Self::Supported),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for SupportedState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for SupportedState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct TooEarlyChange {
    pub call: TooEarlyChangeCall,
    pub check_on: ::chrono::naive::NaiveDate,
    pub estimate_id: ::std::string::String,
    pub headline: Say,
    pub noise: Noise,
    pub path: ::std::vec::Vec<Say>,
    pub subject: Subject,
    pub totals: ChangeTotals,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum TooEarlyChangeCall {
    #[serde(rename = "too_early")]
    TooEarly,
}
impl ::std::fmt::Display for TooEarlyChangeCall {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::TooEarly => f.write_str("too_early"),
        }
    }
}
impl ::std::str::FromStr for TooEarlyChangeCall {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "too_early" => Ok(Self::TooEarly),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for TooEarlyChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for TooEarlyChangeCall {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct TrackRecordPayload {
    pub by_made_at: TrackRecordPayloadByMadeAt,
    pub by_size: TrackRecordPayloadBySize,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum TrackRecordPayloadByMadeAt {
    Scored(Scored),
    NothingScored(NothingScored),
}
impl ::std::convert::From<Scored> for TrackRecordPayloadByMadeAt {
    fn from(value: Scored) -> Self {
        Self::Scored(value)
    }
}
impl ::std::convert::From<NothingScored> for TrackRecordPayloadByMadeAt {
    fn from(value: NothingScored) -> Self {
        Self::NothingScored(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
#[serde(untagged)]
pub enum TrackRecordPayloadBySize {
    Scored(Scored),
    NothingScored(NothingScored),
}
impl ::std::convert::From<Scored> for TrackRecordPayloadBySize {
    fn from(value: Scored) -> Self {
        Self::Scored(value)
    }
}
impl ::std::convert::From<NothingScored> for TrackRecordPayloadBySize {
    fn from(value: NothingScored) -> Self {
        Self::NothingScored(value)
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct TrackRecordRow {
    pub analysis: AnalysisRef,
    pub in_range: InRange,
    pub label: Honesty,
    pub median_error: MedianError,
    pub n: i64,
    pub say: Say,
    pub stratum: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Unavailable {
    pub reasons: ::std::vec::Vec<Reason>,
    pub state: UnavailableState,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct UnavailableGroup {
    pub analysis: AnalysisRef,
    pub kind: UnavailableGroupKind,
    pub reasons: ::std::vec::Vec<Reason>,
    pub title: ::std::string::String,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UnavailableGroupKind {
    #[serde(rename = "unavailable")]
    Unavailable,
}
impl ::std::fmt::Display for UnavailableGroupKind {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Unavailable => f.write_str("unavailable"),
        }
    }
}
impl ::std::str::FromStr for UnavailableGroupKind {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "unavailable" => Ok(Self::Unavailable),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UnavailableGroupKind {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UnavailableGroupKind {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UnavailableState {
    #[serde(rename = "unavailable")]
    Unavailable,
}
impl ::std::fmt::Display for UnavailableState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Unavailable => f.write_str("unavailable"),
        }
    }
}
impl ::std::str::FromStr for UnavailableState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "unavailable" => Ok(Self::Unavailable),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UnavailableState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UnavailableState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Unclear {
    pub say: Say,
    pub state: UnclearState,
    pub why: UnclearWhy,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UnclearState {
    #[serde(rename = "unclear")]
    Unclear,
}
impl ::std::fmt::Display for UnclearState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Unclear => f.write_str("unclear"),
        }
    }
}
impl ::std::str::FromStr for UnclearState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "unclear" => Ok(Self::Unclear),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UnclearState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UnclearState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UnclearWhy {
    #[serde(rename = "too_close")]
    TooClose,
    #[serde(rename = "thin")]
    Thin,
    #[serde(rename = "alone")]
    Alone,
}
impl ::std::fmt::Display for UnclearWhy {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::TooClose => f.write_str("too_close"),
            Self::Thin => f.write_str("thin"),
            Self::Alone => f.write_str("alone"),
        }
    }
}
impl ::std::str::FromStr for UnclearWhy {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "too_close" => Ok(Self::TooClose),
            "thin" => Ok(Self::Thin),
            "alone" => Ok(Self::Alone),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UnclearWhy {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UnclearWhy {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct UploadCommitted {
    pub already_loaded: bool,
    pub restored: bool,
    pub rows_written: i64,
    pub say: Say,
    pub upload_id: ::std::string::String,
}
#[derive(::serde::Serialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[serde(transparent)]
pub struct UploadId(::std::string::String);
impl ::std::ops::Deref for UploadId {
    type Target = ::std::string::String;
    fn deref(&self) -> &::std::string::String {
        &self.0
    }
}
impl ::std::convert::From<UploadId> for ::std::string::String {
    fn from(value: UploadId) -> Self {
        value.0
    }
}
impl ::std::str::FromStr for UploadId {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value)
    }
}
impl ::std::convert::TryFrom<&str> for UploadId {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        if value.chars().count() > 16usize {
            return Err("longer than 16 characters".into());
        }
        if value.chars().count() < 16usize {
            return Err("shorter than 16 characters".into());
        }
        static PATTERN: ::std::sync::LazyLock<::regress::Regex> =
            ::std::sync::LazyLock::new(|| {
                ::regress::Regex::with_flags("^[0-9a-f]{16}$", "u").unwrap()
            });
        if PATTERN.find(value).is_none() {
            return Err("doesn't match pattern \"^[0-9a-f]{16}$\"".into());
        }
        Ok(Self(value.to_string()))
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UploadId {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        ::std::convert::TryFrom::try_from(value.as_str())
    }
}
impl<'de> ::serde::Deserialize<'de> for UploadId {
    fn deserialize<D>(deserializer: D) -> ::std::result::Result<Self, D::Error>
    where
        D: ::serde::Deserializer<'de>,
    {
        ::std::convert::TryFrom::try_from(::std::string::String::deserialize(deserializer)?)
            .map_err(|e: self::error::ConversionError| {
                <D::Error as ::serde::de::Error>::custom(e.to_string())
            })
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct UploadPreview {
    pub already_loaded: bool,
    pub blocked: bool,
    pub breakdown: ::std::vec::Vec<::std::string::String>,
    pub file: ::std::string::String,
    pub first_day: ::chrono::naive::NaiveDate,
    pub ignored_headers: ::std::vec::Vec<::std::string::String>,
    pub known_at: ::chrono::naive::NaiveDate,
    pub last_day: ::chrono::naive::NaiveDate,
    pub level: UploadPreviewLevel,
    pub matched: ::std::vec::Vec<MatchedField>,
    pub next_steps: ::std::vec::Vec<NextStep>,
    pub platform: ::std::string::String,
    pub platform_choices: ::std::vec::Vec<PlatformChoice>,
    pub platform_detected: bool,
    pub quality: ::std::vec::Vec<Issue>,
    pub rows: i64,
    pub say: Say,
    pub upload_id: ::std::string::String,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UploadPreviewLevel {
    #[serde(rename = "ok")]
    Ok,
    #[serde(rename = "warn")]
    Warn,
    #[serde(rename = "block")]
    Block,
}
impl ::std::fmt::Display for UploadPreviewLevel {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Ok => f.write_str("ok"),
            Self::Warn => f.write_str("warn"),
            Self::Block => f.write_str("block"),
        }
    }
}
impl ::std::str::FromStr for UploadPreviewLevel {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "ok" => Ok(Self::Ok),
            "warn" => Ok(Self::Warn),
            "block" => Ok(Self::Block),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UploadPreviewLevel {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UploadPreviewLevel {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct UploadRow {
    pub breakdown: ::std::vec::Vec<::std::string::String>,
    pub file: ::std::string::String,
    pub known_at: ::chrono::naive::NaiveDate,
    pub platform: ::std::string::String,
    pub rows: i64,
    pub state: UploadRowState,
    pub upload_id: ::std::string::String,
}
#[derive(
    ::serde::Deserialize,
    ::serde::Serialize,
    Clone,
    Copy,
    Debug,
    Eq,
    Hash,
    Ord,
    PartialEq,
    PartialOrd,
)]
pub enum UploadRowState {
    #[serde(rename = "live")]
    Live,
    #[serde(rename = "retracted")]
    Retracted,
}
impl ::std::fmt::Display for UploadRowState {
    fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
        match *self {
            Self::Live => f.write_str("live"),
            Self::Retracted => f.write_str("retracted"),
        }
    }
}
impl ::std::str::FromStr for UploadRowState {
    type Err = self::error::ConversionError;
    fn from_str(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        match value {
            "live" => Ok(Self::Live),
            "retracted" => Ok(Self::Retracted),
            _ => Err("invalid value".into()),
        }
    }
}
impl ::std::convert::TryFrom<&str> for UploadRowState {
    type Error = self::error::ConversionError;
    fn try_from(value: &str) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
impl ::std::convert::TryFrom<::std::string::String> for UploadRowState {
    type Error = self::error::ConversionError;
    fn try_from(
        value: ::std::string::String,
    ) -> ::std::result::Result<Self, self::error::ConversionError> {
        value.parse()
    }
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct UploadsPayload {
    pub uploads: ::std::vec::Vec<UploadRow>,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct VersionPayload {
    pub analyses: ::std::vec::Vec<AnalysisRef>,
    pub contract: ::std::string::String,
    pub engine: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Volume {
    pub amount: f64,
    pub unit: ::std::string::String,
}
#[derive(::serde::Deserialize, ::serde::Serialize, Clone, Debug)]
pub struct Window {
    pub end: ::chrono::naive::NaiveDate,
    pub start: ::chrono::naive::NaiveDate,
}
pub mod error {
    pub struct ConversionError(::std::borrow::Cow<'static, str>);
    impl ::std::error::Error for ConversionError {}
    impl ::std::fmt::Display for ConversionError {
        fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> Result<(), ::std::fmt::Error> {
            ::std::fmt::Display::fmt(&self.0, f)
        }
    }
    impl ::std::fmt::Debug for ConversionError {
        fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> Result<(), ::std::fmt::Error> {
            ::std::fmt::Debug::fmt(&self.0, f)
        }
    }
    impl From<&'static str> for ConversionError {
        fn from(value: &'static str) -> Self {
            Self(value.into())
        }
    }
    impl From<String> for ConversionError {
        fn from(value: String) -> Self {
            Self(value.into())
        }
    }
}

pub mod limits {
    pub const CURRENCY_MIN_LENGTH: usize = 3;
    pub const CURRENCY_MAX_LENGTH: usize = 3;
    pub const CURRENCY_PATTERN: &str = "^[A-Z]{3}$";
    pub const DAY_FORMAT_MINIMUM: &str = "2000-01-01";
    pub const DAY_PATTERN: &str = "^[0-9]{4}-[0-9]{2}-[0-9]{2}$";
    pub const DIMENSION_HEADER_MIN_LENGTH: usize = 1;
    pub const DIMENSION_HEADER_MAX_LENGTH: usize = 200;
    pub const DIMENSION_HEADER_PATTERN: &str = "^[^\\u0000-\\u001f\\u007f-\\u009f]*[^\\u0000-\\u001f\\u007f-\\u009f\\u0020\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000][^\\u0000-\\u001f\\u007f-\\u009f]*$";
    pub const DIMENSION_NAME_MIN_LENGTH: usize = 1;
    pub const DIMENSION_NAME_MAX_LENGTH: usize = 40;
    pub const DIMENSION_NAME_PATTERN: &str = "^[A-Za-z0-9_]{1,40}$";
    pub const LIMIT_MINIMUM: u64 = 1;
    pub const LIMIT_MAXIMUM: u64 = 1000;
    pub const LOCAL_FILE_MAX_BYTES: u64 = 268435456;
    pub const NOTE_MAX_LENGTH: usize = 500;
    pub const NOTE_PATTERN: &str = "^[^\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]*$";
    pub const OFFSET_MINIMUM: u64 = 0;
    pub const OFFSET_MAXIMUM: u64 = 10000000;
    pub const RECOMMENDATION_ID_MIN_LENGTH: usize = 1;
    pub const RECOMMENDATION_ID_MAX_LENGTH: usize = 64;
    pub const RECOMMENDATION_ID_PATTERN: &str = "^[A-Za-z0-9-]{1,64}$";
    pub const ROUTE_ID_MIN_LENGTH: usize = 1;
    pub const ROUTE_ID_MAX_LENGTH: usize = 128;
    pub const ROUTE_ID_PATTERN: &str = "^(?!\\.+$)[A-Za-z0-9._:~-]{1,128}$";
    pub const UPLOAD_ID_MIN_LENGTH: usize = 16;
    pub const UPLOAD_ID_MAX_LENGTH: usize = 16;
    pub const UPLOAD_ID_PATTERN: &str = "^[0-9a-f]{16}$";
}
