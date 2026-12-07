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

pub fn change_pct(prev: f64, cur: f64) -> String {
    if prev == 0.0 {
        return "new".to_owned();
    }
    let x = cur / prev - 1.0;
    if x.abs() < 0.005 {
        return "no change".to_owned();
    }
    let whole = (x * 100.0).round_ties_even();
    if whole >= 0.0 {
        format!("+{}%", whole.abs() as i64)
    } else {
        format!("-{}%", whole.abs() as i64)
    }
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

#[cfg(test)]
mod change_pct_tests {
    use super::change_pct;

    #[test]
    fn the_change_percent_reads_exactly_as_the_engine_says_it() {
        assert_eq!(change_pct(200.0, 225.0), "+12%");
        assert_eq!(change_pct(1000.0, 1002.0), "no change");
        assert_eq!(change_pct(0.0, 5.0), "new");
        assert_eq!(change_pct(100.0, 50.0), "-50%");
        assert_eq!(change_pct(400.0, 406.0), "+1%");
        assert_eq!(change_pct(100.0, 87.0), "-13%");
    }
}
