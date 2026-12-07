use adperf_client::contract::{
    CampaignPayload, ChangeTotals, ChangesPayload, ChangesPayloadCampaignsItem, DayForecast,
    DaysGroup, Noise, RankedClaim, RankedClaimMetric, Say, SegmentCut, SegmentsPayload, Subject,
    UnavailableGroup,
};

use crate::text::group;

pub enum Horizon<'a> {
    Open(&'a DaysGroup),
    Closed(&'a UnavailableGroup),
}

impl Horizon<'_> {
    pub fn title(&self) -> &str {
        match self {
            Horizon::Open(found) => &found.title,
            Horizon::Closed(found) => &found.title,
        }
    }

    pub fn label(&self) -> String {
        let params = match self {
            Horizon::Open(found) => &found.analysis.params,
            Horizon::Closed(found) => &found.analysis.params,
        };
        params
            .split(',')
            .find_map(|part| part.strip_prefix("horizon="))
            .map_or_else(|| self.title().to_owned(), |n| format!("by day {n}"))
    }
}

pub fn horizons(campaign: &CampaignPayload) -> Vec<Horizon<'_>> {
    campaign
        .horizons
        .iter()
        .map(Horizon::Open)
        .chain(campaign.unavailable.iter().map(Horizon::Closed))
        .collect()
}

pub fn days(campaign: &CampaignPayload, horizon: usize) -> &[DayForecast] {
    campaign
        .horizons
        .get(horizon)
        .map_or(&[], |found| found.days.as_slice())
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Call {
    Shift,
    Steady,
    TooEarly,
}

impl Call {
    pub fn word(self) -> &'static str {
        match self {
            Call::Shift => "shift",
            Call::Steady => "steady",
            Call::TooEarly => "too early",
        }
    }
}

pub struct Change<'a> {
    pub call: Call,
    pub subject: &'a Subject,
    pub totals: &'a ChangeTotals,
    pub noise: &'a Noise,
    pub headline: &'a Say,
    pub path: &'a [Say],
    pub check_on: Option<String>,
}

pub fn change(item: &ChangesPayloadCampaignsItem) -> Change<'_> {
    match item {
        ChangesPayloadCampaignsItem::ShiftChange(c) => Change {
            call: Call::Shift,
            subject: &c.subject,
            totals: &c.totals,
            noise: &c.noise,
            headline: &c.headline,
            path: &c.path,
            check_on: None,
        },
        ChangesPayloadCampaignsItem::SteadyChange(c) => Change {
            call: Call::Steady,
            subject: &c.subject,
            totals: &c.totals,
            noise: &c.noise,
            headline: &c.headline,
            path: &c.path,
            check_on: None,
        },
        ChangesPayloadCampaignsItem::TooEarlyChange(c) => Change {
            call: Call::TooEarly,
            subject: &c.subject,
            totals: &c.totals,
            noise: &c.noise,
            headline: &c.headline,
            path: &c.path,
            check_on: Some(c.check_on.to_string()),
        },
    }
}

pub fn changes(payload: &ChangesPayload) -> Vec<Change<'_>> {
    payload.campaigns.iter().map(change).collect()
}

pub fn percent(from: f64, to: f64) -> Option<i64> {
    (from > 0.0).then(|| ((to - from) / from * 100.0).round() as i64)
}

pub fn ranking(segments: &SegmentsPayload) -> Vec<(&SegmentCut, &RankedClaim)> {
    segments
        .cuts
        .iter()
        .flat_map(|cut| cut.ranked.iter().map(move |claim| (cut, claim)))
        .collect()
}

pub fn segment_text(claim: &RankedClaim) -> String {
    format!(
        "{} = {}",
        claim.segment.breakdown,
        claim.segment.values.join(", ")
    )
}

pub fn metric_text(metric: RankedClaimMetric, value: f64) -> String {
    match metric {
        RankedClaimMetric::Ctr | RankedClaimMetric::Cvr => format!("{:.2}%", value * 100.0),
        RankedClaimMetric::Cpa => format!("{value:.2}"),
        RankedClaimMetric::Conversions | RankedClaimMetric::Clicks => group(value),
    }
}
