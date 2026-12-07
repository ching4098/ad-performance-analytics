use serde::Deserialize;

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
