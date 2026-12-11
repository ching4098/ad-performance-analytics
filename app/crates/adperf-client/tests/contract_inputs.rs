use adperf_client::contract::{ChangesParams, DecisionRequest};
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
