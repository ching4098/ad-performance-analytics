use adperf_client::contract::{ChangesParams, DecisionRequest};
use adperf_client::route::{Decision, Route};
use adperf_client::upload::{DimensionName, Header};
use serde_json::{Value, json};

fn decision(note: &str) -> Result<DecisionRequest, serde_json::Error> {
    serde_json::from_value(json!({"id": "abc-1", "verdict": "approved", "note": note}))
}

#[test]
fn the_generated_note_refuses_what_the_schema_pattern_refuses() {
    assert!(decision(&"n".repeat(500)).is_ok());
    assert!(decision(&"é".repeat(500)).is_ok());
    assert!(decision("two\nlines").is_ok());
    assert!(decision(&"n".repeat(501)).is_err());
    assert!(decision("tab\there").is_err());
    assert!(decision("nul\u{0}here").is_err());
    assert!(decision("del\u{7f}here").is_err());
    assert!(decision("c1\u{85}here").is_err());
}

#[test]
fn the_generated_id_refuses_what_the_schema_pattern_refuses() {
    let id = |text: &str| -> Result<DecisionRequest, serde_json::Error> {
        serde_json::from_value(json!({"id": text, "verdict": "pending"}))
    };
    assert!(id(&"a".repeat(64)).is_ok());
    assert!(id(&"a".repeat(65)).is_err());
    assert!(id("").is_err());
    assert!(id("a b").is_err());
    assert!(id("a_b").is_err());
}

#[test]
fn the_generated_note_limits_equal_the_committed_schema() {
    let text = std::fs::read_to_string(
        std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../../docs/contract/v1.schema.json"),
    )
    .expect("schema");
    let schema: Value = serde_json::from_str(&text).expect("schema is json");
    let note = &schema["$defs"]["DecisionRequest"]["properties"]["note"];
    assert_eq!(note["maxLength"], 500);
    let pattern = note["pattern"].as_str().expect("pattern");
    let regex = regress::Regex::with_flags(pattern, "u").expect("pattern compiles");
    assert!(regex.find("fine").is_some());
    assert!(regex.find("not\u{1}fine").is_none());
}

#[test]
fn changes_params_serialise_without_nulls() {
    let params: ChangesParams = serde_json::from_value(json!({"since": "2026-03-02"})).unwrap();
    assert_eq!(
        serde_json::to_value(&params).unwrap(),
        json!({"since": "2026-03-02"})
    );
    assert!(serde_json::from_value::<ChangesParams>(json!({"since": "2026-02-31"})).is_err());
}

fn schema() -> Value {
    let text = std::fs::read_to_string(
        std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../../docs/contract/v1.schema.json"),
    )
    .expect("schema");
    serde_json::from_str(&text).expect("schema is json")
}

fn input(name: &str) -> Value {
    schema()["$defs"][name].clone()
}

fn matches(def: &Value, text: &str) -> bool {
    let pattern = def["pattern"].as_str().expect("pattern");
    let regex = regress::Regex::with_flags(pattern, "u").expect("pattern compiles");
    let count = text.chars().count() as u64;
    let long_enough = def["minLength"].as_u64().is_none_or(|low| count >= low);
    let short_enough = def["maxLength"].as_u64().is_none_or(|high| count <= high);
    long_enough && short_enough && regex.find(text).is_some()
}

fn texts() -> Vec<String> {
    let text = std::fs::read_to_string(
        std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../../tests/fixtures/text_corpus.json"),
    )
    .expect("corpus");
    let corpus: Value = serde_json::from_str(&text).expect("corpus is json");
    let mut all: Vec<String> = corpus["texts"]
        .as_array()
        .expect("texts")
        .iter()
        .map(|t| t.as_str().expect("text").to_owned())
        .collect();
    let repeated = &corpus["repeated"];
    for unit in repeated["chars"].as_array().expect("chars") {
        for count in repeated["counts"].as_array().expect("counts") {
            let count = count.as_u64().expect("count") as usize;
            all.push(unit.as_str().expect("char").repeat(count));
        }
    }
    all
}

#[test]
fn the_client_limits_equal_the_committed_schema() {
    assert_eq!(
        Some(adperf_client::route::NOTE_LIMIT as u64),
        input("Note")["maxLength"].as_u64()
    );
    assert_eq!(
        Some(adperf_client::route::ID_LIMIT as u64),
        input("RecommendationId")["maxLength"].as_u64()
    );
    assert_eq!(
        Some(adperf_client::route::SEGMENT_LIMIT as u64),
        input("RouteId")["maxLength"].as_u64()
    );
    assert_eq!(
        Some(adperf_client::route::EARLIEST_DAY),
        input("Day")["formatMinimum"].as_str()
    );
    assert_eq!(
        Some(adperf_client::upload::SIZE_LIMIT),
        input("LocalFile")["maxBytes"].as_u64()
    );
    assert_eq!(
        Some(adperf_client::upload::NAME_LIMIT as u64),
        input("DimensionName")["maxLength"].as_u64()
    );
    assert_eq!(
        Some(adperf_client::upload::HEADER_LIMIT as u64),
        input("DimensionHeader")["maxLength"].as_u64()
    );
}

#[test]
fn a_route_segment_accepts_what_the_route_id_schema_accepts() {
    let def = input("RouteId");
    for text in texts() {
        let route = serde_json::from_value::<Route>(json!({"route": "campaign", "id": text}));
        assert_eq!(route.is_ok(), matches(&def, &text), "{text:?}");
    }
}

#[test]
fn a_decision_accepts_the_ids_and_notes_the_schema_accepts() {
    let id = input("RecommendationId");
    let note = input("Note");
    for text in texts() {
        let by_id = serde_json::from_value::<Decision>(json!({"id": text, "verdict": "approved"}));
        assert_eq!(by_id.is_ok(), matches(&id, &text), "id {text:?}");
        let by_note = serde_json::from_value::<Decision>(
            json!({"id": "r-1", "verdict": "approved", "note": text}),
        );
        assert_eq!(by_note.is_ok(), matches(&note, &text), "note {text:?}");
    }
}

#[test]
fn an_upload_override_accepts_the_names_and_headers_the_schema_accepts() {
    let name = input("DimensionName");
    let header = input("DimensionHeader");
    for text in texts() {
        assert_eq!(
            DimensionName::try_from(text.clone()).is_ok(),
            matches(&name, &text),
            "name {text:?}"
        );
        assert_eq!(
            Header::try_from(text.clone()).is_ok(),
            matches(&header, &text),
            "header {text:?}"
        );
    }
}

#[test]
fn a_day_is_the_schema_shape_on_the_calendar_and_not_before_the_earliest_day() {
    let def = input("Day");
    let earliest = def["formatMinimum"].as_str().expect("floor");
    for text in [
        "1999-12-31",
        "2000-01-01",
        "2026-02-28",
        "2026-02-29",
        "2026-02-31",
        "2024-02-29",
        "0001-01-01",
        "20260302",
        "2026-W10-1",
        "2026-3-2",
        "9999-12-31",
    ] {
        let part =
            |range: std::ops::Range<usize>| text.get(range).and_then(|p| p.parse::<u32>().ok());
        let real = text.len() == 10
            && match (part(0..4), part(5..7), part(8..10)) {
                (Some(y), Some(m), Some(d)) => {
                    chrono::NaiveDate::from_ymd_opt(y as i32, m, d).is_some()
                }
                _ => false,
            };
        let wanted = matches(&def, text) && real && text >= earliest;
        let route = serde_json::from_value::<Route>(json!({"route": "home", "as_of": text}));
        assert_eq!(route.is_ok(), wanted, "{text:?}");
    }
}

#[test]
fn a_limit_and_an_offset_take_the_schema_range() {
    for (name, key) in [("Limit", "limit"), ("Offset", "offset")] {
        let def = input(name);
        let low = def["minimum"].as_u64().expect("minimum");
        let high = def["maximum"].as_u64().expect("maximum");
        for value in [low.saturating_sub(1), low, high, high + 1] {
            let mut route = json!({"route": "home"});
            route[key] = json!(value);
            let wanted = (low..=high).contains(&value);
            assert_eq!(
                serde_json::from_value::<Route>(route).is_ok(),
                wanted,
                "{key}={value}"
            );
        }
    }
}

#[test]
fn a_limit_and_an_offset_take_the_integers_the_service_reads_from_a_query() {
    let written = regress::Regex::new("^-?[0-9]+$").expect("pattern");
    for (name, key) in [("Limit", "limit"), ("Offset", "offset")] {
        let def = input(name);
        let low = def["minimum"].as_i64().expect("minimum");
        let high = def["maximum"].as_i64().expect("maximum");
        for text in [
            "-0", "0", "1", "50", "1000", "1001", "10000000", "10000001", "-1", "0.0", "1.0",
            "1e0", "5e1", "1e3", "1000.0", "0.5", "1e400",
        ] {
            let wanted = written.find(text).is_some()
                && text
                    .parse::<i64>()
                    .is_ok_and(|value| (low..=high).contains(&value));
            let route: Result<Route, _> =
                serde_json::from_str(&format!(r#"{{"route":"home","{key}":{text}}}"#));
            assert_eq!(route.is_ok(), wanted, "{key}={text}");
        }
    }
}
