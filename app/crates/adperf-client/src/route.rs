use serde::{Deserialize, Deserializer};

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Day(String);

impl TryFrom<String> for Day {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        let bytes = text.as_bytes();
        let shaped = bytes.len() == 10
            && bytes.iter().enumerate().all(|(i, b)| match i {
                4 | 7 => *b == b'-',
                _ => b.is_ascii_digit(),
            });
        let number = |range: std::ops::Range<usize>| text[range].parse::<u32>().unwrap_or(0);
        if shaped && (1..=12).contains(&number(5..7)) && (1..=31).contains(&number(8..10)) {
            Ok(Day(text))
        } else {
            Err(format!("{text:?} is not a day like 2026-03-02"))
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct Segment(String);

impl Segment {
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl TryFrom<String> for Segment {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        let allowed = |c: char| c.is_ascii_alphanumeric() || "-_.:~".contains(c);
        if !text.is_empty() && text.chars().all(allowed) && !text.chars().all(|c| c == '.') {
            Ok(Segment(text))
        } else {
            Err(format!("{text:?} cannot be used in a route path"))
        }
    }
}

pub const NOTE_LIMIT: usize = 500;
pub const ID_LIMIT: usize = 64;

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(try_from = "String")]
pub struct RecommendationId(String);

impl TryFrom<String> for RecommendationId {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        let allowed = |c: char| c.is_ascii_alphanumeric() || c == '-';
        if !text.is_empty() && text.len() <= ID_LIMIT && text.chars().all(allowed) {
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

impl TryFrom<String> for Note {
    type Error = String;

    fn try_from(text: String) -> Result<Self, String> {
        if text.chars().count() > NOTE_LIMIT {
            Err(format!("a note is at most {NOTE_LIMIT} characters"))
        } else if text.chars().any(|c| c.is_control() && c != '\n') {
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

#[derive(Clone, Debug, PartialEq, Eq, Deserialize)]
#[serde(tag = "route", rename_all = "snake_case", deny_unknown_fields)]
pub enum Route {
    Hello,
    Home {
        as_of: Option<Day>,
        limit: Option<u32>,
        offset: Option<u32>,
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
        limit: Option<u32>,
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
    value.as_ref().map(|d| d.0.clone())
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
                    ("limit", limit.map(|n| n.to_string())),
                    ("offset", offset.map(|n| n.to_string())),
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
                    ("limit", limit.map(|n| n.to_string()))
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
}
