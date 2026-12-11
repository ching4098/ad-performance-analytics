use std::fmt::Write as _;

use serde::{Deserialize, Deserializer};

use crate::contract::limits;

pub const NOTE_LIMIT: usize = limits::NOTE_MAX_LENGTH;
pub const ID_LIMIT: usize = limits::RECOMMENDATION_ID_MAX_LENGTH;
pub const SEGMENT_LIMIT: usize = limits::ROUTE_ID_MAX_LENGTH;
pub const EARLIEST_DAY: &str = limits::DAY_FORMAT_MINIMUM;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Day {
    year: u16,
    month: u8,
    day: u8,
}

fn is_leap(year: u16) -> bool {
    year.is_multiple_of(4) && (!year.is_multiple_of(100) || year.is_multiple_of(400))
}

fn days_in_month(year: u16, month: u8) -> u8 {
    match month {
        2 if is_leap(year) => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

impl Day {
    fn parse(bytes: &[u8]) -> Option<Day> {
        let bytes: [u8; 10] = bytes.try_into().ok()?;
        if bytes[4] != b'-' || bytes[7] != b'-' {
            return None;
        }
        let number = |range: std::ops::Range<usize>| {
            bytes[range].iter().try_fold(0u16, |total, b| {
                b.is_ascii_digit().then(|| total * 10 + u16::from(b - b'0'))
            })
        };
        let year = number(0..4)?;
        let month = u8::try_from(number(5..7)?).ok()?;
        let day = u8::try_from(number(8..10)?).ok()?;
        let real = year >= 1
            && (1..=12).contains(&month)
            && (1..=days_in_month(year, month)).contains(&day);
        let early = bytes.as_slice() < EARLIEST_DAY.as_bytes();
        (real && !early).then_some(Day { year, month, day })
    }

    fn bytes(self) -> [u8; 10] {
        let digit = |n: u16, place: u16| b'0' + u8::try_from(n / place % 10).unwrap_or(0);
        let (month, day) = (u16::from(self.month), u16::from(self.day));
        [
            digit(self.year, 1000),
            digit(self.year, 100),
            digit(self.year, 10),
            digit(self.year, 1),
            b'-',
            digit(month, 10),
            digit(month, 1),
            b'-',
            digit(day, 10),
            digit(day, 1),
        ]
    }
}

impl std::fmt::Display for Day {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        self.bytes()
            .into_iter()
            .try_for_each(|b| f.write_char(char::from(b)))
    }
}

impl TryFrom<String> for Day {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        Day::parse(text.as_bytes()).ok_or_else(|| {
            format!("{text:?} is not a day like 2026-03-02, on or after {EARLIEST_DAY}")
        })
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Segment(String);

impl Segment {
    fn accepts(bytes: &[u8]) -> bool {
        let allowed = |b: &u8| b.is_ascii_alphanumeric() || b"-_.:~".contains(b);
        !bytes.is_empty()
            && bytes.len() <= SEGMENT_LIMIT
            && bytes.iter().all(allowed)
            && !bytes.iter().all(|b| *b == b'.')
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl TryFrom<String> for Segment {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if Segment::accepts(text.as_bytes()) {
            Ok(Segment(text))
        } else {
            Err(format!(
                "{text:?} cannot be used in a route path (1 to {SEGMENT_LIMIT} letters, digits or - _ . : ~, not only dots)"
            ))
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct RecommendationId(String);

impl RecommendationId {
    fn accepts(bytes: &[u8]) -> bool {
        let allowed = |b: &u8| b.is_ascii_alphanumeric() || *b == b'-';
        !bytes.is_empty() && bytes.len() <= ID_LIMIT && bytes.iter().all(allowed)
    }
}

impl TryFrom<String> for RecommendationId {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if RecommendationId::accepts(text.as_bytes()) {
            Ok(RecommendationId(text))
        } else {
            Err(format!(
                "{text:?} is not a recommendation id (1 to {ID_LIMIT} letters, digits or dashes)"
            ))
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Verdict {
    Approved,
    Rejected,
    Pending,
}

impl Verdict {
    fn word(self) -> &'static str {
        match self {
            Verdict::Approved => "approved",
            Verdict::Rejected => "rejected",
            Verdict::Pending => "pending",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Note(String);

impl Note {
    fn over(text: &str, limit: usize) -> bool {
        text.chars().nth(limit).is_some()
    }

    fn has_control(text: &str) -> bool {
        text.chars().any(|c| c.is_control() && c != '\n')
    }
}

impl TryFrom<String> for Note {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if Note::over(&text, NOTE_LIMIT) {
            Err(format!("a note is at most {NOTE_LIMIT} characters"))
        } else if Note::has_control(&text) {
            Err("a note cannot hold control characters".into())
        } else {
            Ok(Note(text))
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Decision {
    id: RecommendationId,
    verdict: Verdict,
    #[serde(default, deserialize_with = "absent_not_null")]
    note: Option<Note>,
}

fn absent_not_null<'de, D: Deserializer<'de>>(found: D) -> Result<Option<Note>, D::Error> {
    Note::deserialize(found).map(Some)
}

impl Decision {
    pub const TARGET: &'static str = "/decision";

    pub fn body(&self) -> String {
        let mut body = serde_json::json!({"id": self.id.0, "verdict": self.verdict.word()});
        if let Some(note) = &self.note {
            body["note"] = serde_json::Value::String(note.0.clone());
        }
        body.to_string()
    }
}

fn count(found: &serde_json::Number, low: u64, high: u64) -> Option<u32> {
    let value = match found.as_u64() {
        Some(whole) => whole,
        None => {
            let real = found.as_f64()?;
            let whole = real.is_finite() && real.fract() == 0.0;
            let inside = real >= low as f64 && real <= high as f64;
            if !(whole && inside) {
                return None;
            }
            real as u64
        }
    };
    if (low..=high).contains(&value) {
        u32::try_from(value).ok()
    } else {
        None
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "serde_json::Number")]
pub struct Limit(u32);

impl TryFrom<serde_json::Number> for Limit {
    type Error = String;

    fn try_from(found: serde_json::Number) -> Result<Self, String> {
        count(&found, limits::LIMIT_MINIMUM, limits::LIMIT_MAXIMUM)
            .map(Limit)
            .ok_or_else(|| {
                format!(
                    "{found} is not a limit (a whole number from {} to {})",
                    limits::LIMIT_MINIMUM,
                    limits::LIMIT_MAXIMUM
                )
            })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "serde_json::Number")]
pub struct Offset(u32);

impl TryFrom<serde_json::Number> for Offset {
    type Error = String;

    fn try_from(found: serde_json::Number) -> Result<Self, String> {
        count(&found, limits::OFFSET_MINIMUM, limits::OFFSET_MAXIMUM)
            .map(Offset)
            .ok_or_else(|| {
                format!(
                    "{found} is not an offset (a whole number from {} to {})",
                    limits::OFFSET_MINIMUM,
                    limits::OFFSET_MAXIMUM
                )
            })
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(tag = "route", rename_all = "snake_case", deny_unknown_fields)]
pub enum Route {
    Hello,
    Home {
        as_of: Option<Day>,
        limit: Option<Limit>,
        offset: Option<Offset>,
    },
    Campaign {
        id: Segment,
        as_of: Option<Day>,
    },
    Segments {
        campaign: Segment,
        as_of: Option<Day>,
    },
    Readiness {
        as_of: Option<Day>,
    },
    Recommendations {
        as_of: Option<Day>,
        limit: Option<Limit>,
    },
    Changes {
        as_of: Option<Day>,
        since: Option<Day>,
    },
    TrackRecord {
        as_of: Option<Day>,
    },
    Why {
        estimate_id: Segment,
    },
    Jobs,
    Job {
        id: Segment,
    },
    Uploads,
}

fn query(pairs: &[(&str, Option<String>)]) -> String {
    let parts: Vec<String> = pairs
        .iter()
        .filter_map(|(name, value)| value.as_ref().map(|v| format!("{name}={v}")))
        .collect();
    if parts.is_empty() {
        String::new()
    } else {
        format!("?{}", parts.join("&"))
    }
}

fn day(value: &Option<Day>) -> Option<String> {
    value.map(|d| d.to_string())
}

impl Route {
    pub fn target(&self) -> String {
        match self {
            Route::Hello => "/hello".into(),
            Route::Home {
                as_of,
                limit,
                offset,
            } => format!(
                "/home{}",
                query(&[
                    ("as_of", day(as_of)),
                    ("limit", limit.map(|n| n.0.to_string())),
                    ("offset", offset.map(|n| n.0.to_string())),
                ])
            ),
            Route::Campaign { id, as_of } => {
                format!("/campaigns/{}{}", id.0, query(&[("as_of", day(as_of))]))
            }
            Route::Segments { campaign, as_of } => {
                format!(
                    "/segments/{}{}",
                    campaign.0,
                    query(&[("as_of", day(as_of))])
                )
            }
            Route::Readiness { as_of } => format!("/readiness{}", query(&[("as_of", day(as_of))])),
            Route::Recommendations { as_of, limit } => format!(
                "/recommendations{}",
                query(&[
                    ("as_of", day(as_of)),
                    ("limit", limit.map(|n| n.0.to_string()))
                ])
            ),
            Route::Changes { as_of, since } => format!(
                "/changes{}",
                query(&[("as_of", day(as_of)), ("since", day(since))])
            ),
            Route::TrackRecord { as_of } => {
                format!("/track-record{}", query(&[("as_of", day(as_of))]))
            }
            Route::Why { estimate_id } => format!("/why/{}", estimate_id.0),
            Route::Jobs => "/jobs".into(),
            Route::Uploads => "/uploads".into(),
            Route::Job { id } => format!("/jobs/{}", id.0),
        }
    }
}

#[cfg(kani)]
mod proofs;

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn parse(value: serde_json::Value) -> Result<Route, serde_json::Error> {
        serde_json::from_value(value)
    }

    fn target(value: serde_json::Value) -> String {
        parse(value).expect("route parses").target()
    }

    #[test]
    fn every_route_maps_to_a_path_the_service_serves() {
        let served = [
            "/hello",
            "/home",
            "/campaigns/",
            "/segments/",
            "/readiness",
            "/recommendations",
            "/changes",
            "/track-record",
            "/why/",
            "/jobs",
            "/jobs/",
            "/uploads",
        ];
        let routes = [
            json!({"route": "hello"}),
            json!({"route": "home"}),
            json!({"route": "campaign", "id": "c1"}),
            json!({"route": "segments", "campaign": "c1"}),
            json!({"route": "readiness"}),
            json!({"route": "recommendations"}),
            json!({"route": "changes"}),
            json!({"route": "track_record"}),
            json!({"route": "why", "estimate_id": "abc"}),
            json!({"route": "jobs"}),
            json!({"route": "job", "id": "j1"}),
            json!({"route": "uploads"}),
        ];
        for route in routes {
            let path = target(route);
            assert!(
                served.iter().any(|s| path.starts_with(s)),
                "{path} is not served"
            );
        }
    }

    #[test]
    fn query_values_are_carried_and_optional() {
        assert_eq!(target(json!({"route": "home"})), "/home");
        assert_eq!(
            target(json!({"route": "home", "as_of": "2026-01-09", "limit": 5, "offset": 10})),
            "/home?as_of=2026-01-09&limit=5&offset=10"
        );
        assert_eq!(
            target(json!({"route": "changes", "since": "2026-01-02"})),
            "/changes?since=2026-01-02"
        );
    }

    #[test]
    fn a_free_form_path_or_unknown_route_is_refused() {
        assert!(parse(json!({"route": "shutdown"})).is_err());
        assert!(parse(json!({"route": "decision"})).is_err());
        assert!(parse(json!({"path": "/shutdown"})).is_err());
        assert!(parse(json!({"route": "home", "path": "/x"})).is_err());
    }

    fn decision(value: serde_json::Value) -> Result<Decision, serde_json::Error> {
        serde_json::from_value(value)
    }

    #[test]
    fn a_decision_becomes_the_body_the_service_takes() {
        let plain = decision(json!({"id": "r-a4913980ce", "verdict": "approved"})).expect("ok");
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(&plain.body()).expect("json"),
            json!({"id": "r-a4913980ce", "verdict": "approved"})
        );
        let noted = decision(json!({"id": "r-1", "verdict": "rejected", "note": "later\nplease"}))
            .expect("ok");
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(&noted.body()).expect("json"),
            json!({"id": "r-1", "verdict": "rejected", "note": "later\nplease"})
        );
        assert_eq!(Decision::TARGET, "/decision");
    }

    #[test]
    fn a_decision_needs_a_clean_id() {
        let long = "a".repeat(ID_LIMIT + 1);
        for bad in ["", "r/1", "r 1", "../x", "r-1?x=1", "r_1", long.as_str()] {
            assert!(
                decision(json!({"id": bad, "verdict": "approved"})).is_err(),
                "{bad:?}"
            );
        }
        let longest = "a".repeat(ID_LIMIT);
        assert!(decision(json!({"id": longest, "verdict": "approved"})).is_ok());
    }

    #[test]
    fn a_decision_takes_approved_rejected_or_pending_to_undo() {
        for good in ["approved", "rejected", "pending"] {
            let made = decision(json!({"id": "r-1", "verdict": good})).expect(good);
            assert_eq!(
                serde_json::from_str::<serde_json::Value>(&made.body()).expect("json"),
                json!({"id": "r-1", "verdict": good})
            );
        }
        for bad in ["Pending", "Approved", "approve", "", "undo"] {
            assert!(
                decision(json!({"id": "r-1", "verdict": bad})).is_err(),
                "{bad:?}"
            );
        }
        assert!(decision(json!({"id": "r-1"})).is_err());
        assert!(decision(json!({"verdict": "approved"})).is_err());
    }

    #[test]
    fn a_decision_note_is_capped_and_plain() {
        let at_cap = "n".repeat(NOTE_LIMIT);
        let over = "n".repeat(NOTE_LIMIT + 1);
        assert!(decision(json!({"id": "r-1", "verdict": "approved", "note": at_cap})).is_ok());
        assert!(decision(json!({"id": "r-1", "verdict": "approved", "note": over})).is_err());
        assert!(decision(json!({"id": "r-1", "verdict": "approved", "note": "a\u{7}b"})).is_err());
        let wide = "é".repeat(NOTE_LIMIT);
        assert!(decision(json!({"id": "r-1", "verdict": "approved", "note": wide})).is_ok());
    }

    #[test]
    fn a_decision_note_is_left_out_never_null() {
        let absent = decision(json!({"id": "r-1", "verdict": "approved"})).expect("ok");
        assert_eq!(absent.note, None);
        assert!(decision(json!({"id": "r-1", "verdict": "approved", "note": null})).is_err());
    }

    #[test]
    fn a_note_refuses_the_two_byte_control_characters() {
        for (text, ok) in [("a\u{85}b", false), ("a\u{9f}", false), ("a\u{a0}b", true)] {
            assert_eq!(
                decision(json!({"id": "r-1", "verdict": "approved", "note": text})).is_ok(),
                ok,
                "{text:?}"
            );
        }
    }

    #[test]
    fn a_decision_cannot_carry_a_path_or_extra_fields() {
        assert!(
            decision(json!({"id": "r-1", "verdict": "approved", "path": "/shutdown"})).is_err()
        );
        assert!(
            decision(json!({"id": "r-1", "verdict": "approved", "as_of": "2026-01-01"})).is_err()
        );
    }

    #[test]
    fn path_arguments_cannot_escape_their_segment() {
        for bad in [
            "", ".", "..", "...", "a/b", "../hello", "a?b=c", "a b", "a#b", "%2e%2e",
        ] {
            assert!(
                parse(json!({"route": "campaign", "id": bad})).is_err(),
                "{bad:?}"
            );
        }
    }

    #[test]
    fn days_must_be_real_looking_dates() {
        for bad in [
            "2026-1-9",
            "2026-13-01",
            "2026-01-32",
            "20260109",
            "2026-01-09&x=1",
        ] {
            assert!(
                parse(json!({"route": "home", "as_of": bad})).is_err(),
                "{bad:?}"
            );
        }
    }

    #[test]
    fn a_day_that_is_not_on_the_calendar_is_refused() {
        for bad in [
            "2026-02-31",
            "2026-02-29",
            "2100-02-29",
            "2026-04-31",
            "2026-06-31",
            "2026-09-31",
            "2026-11-31",
            "0000-01-01",
            "0001-01-01",
            "1999-12-31",
            "2026-00-10",
            "2026-01-00",
            "+026-01-01",
            "２０２６-01-01",
        ] {
            assert!(
                parse(json!({"route": "home", "as_of": bad})).is_err(),
                "{bad:?}"
            );
        }
        for good in [
            "2024-02-29",
            "2000-02-29",
            "2026-02-28",
            "2000-01-01",
            "9999-12-31",
        ] {
            assert!(
                parse(json!({"route": "home", "as_of": good})).is_ok(),
                "{good:?}"
            );
        }
    }

    #[test]
    fn day_agrees_with_chrono_from_the_earliest_day_over_two_leap_cycles() {
        let earliest = Day::try_from(EARLIEST_DAY.to_owned()).expect("the earliest day is a day");
        let earliest = chrono::NaiveDate::from_ymd_opt(
            i32::from(earliest.year),
            u32::from(earliest.month),
            u32::from(earliest.day),
        )
        .expect("a real date");
        for year in 1990..=2800u16 {
            for month in 1..=12u8 {
                for day in 1..=31u8 {
                    let text = format!("{year:04}-{month:02}-{day:02}");
                    let wanted = chrono::NaiveDate::from_ymd_opt(
                        i32::from(year),
                        u32::from(month),
                        u32::from(day),
                    )
                    .is_some_and(|date| date >= earliest);
                    assert_eq!(Day::parse(text.as_bytes()).is_some(), wanted, "{text}");
                }
            }
        }
    }

    #[test]
    fn a_limit_or_offset_outside_its_schema_range_is_refused() {
        let home = |key: &str, value: serde_json::Value| {
            let mut route = json!({"route": "home"});
            route[key] = value;
            parse(route)
        };
        assert!(home("limit", json!(1)).is_ok());
        assert!(home("limit", json!(1000)).is_ok());
        assert!(home("limit", json!(0)).is_err());
        assert!(home("limit", json!(1001)).is_err());
        assert!(home("offset", json!(0)).is_ok());
        assert!(home("offset", json!(10_000_000)).is_ok());
        assert!(home("offset", json!(10_000_001)).is_err());
        assert!(home("limit", json!(4_294_967_296u64)).is_err());
        assert!(home("limit", json!(-1)).is_err());
        assert!(home("offset", json!(1.5)).is_err());
        assert!(home("offset", json!("5")).is_err());
        let recommendations = json!({"route": "recommendations", "limit": 1001});
        assert!(parse(recommendations).is_err());
    }

    #[test]
    fn a_whole_number_written_as_a_real_counts_as_the_schema_integer_reads_it() {
        let target = |text: &str| {
            serde_json::from_str::<Route>(&format!(r#"{{"route": "home", {text}}}"#))
                .map(|route| route.target())
        };
        assert_eq!(target(r#""offset": -0"#).expect("route"), "/home?offset=0");
        assert_eq!(target(r#""offset": 0.0"#).expect("route"), "/home?offset=0");
        assert_eq!(target(r#""limit": 5e1"#).expect("route"), "/home?limit=50");
        assert_eq!(
            target(r#""limit": 1000.0"#).expect("route"),
            "/home?limit=1000"
        );
        assert!(target(r#""limit": -0"#).is_err());
        assert!(target(r#""limit": 0.0"#).is_err());
        assert!(target(r#""limit": 1000.5"#).is_err());
        assert!(target(r#""offset": -1.0"#).is_err());
    }

    #[test]
    fn a_segment_is_at_most_the_schema_length() {
        let longest = "a".repeat(SEGMENT_LIMIT);
        let over = "a".repeat(SEGMENT_LIMIT + 1);
        assert!(parse(json!({"route": "campaign", "id": longest})).is_ok());
        assert!(parse(json!({"route": "campaign", "id": over})).is_err());
    }
}
