use std::fs;
use std::path::PathBuf;

use adperf_client::contract::AdperfContract;
use serde_json::{Value, json};

fn fixtures() -> Vec<(String, Value)> {
    let dir = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures");
    let mut found: Vec<(String, Value)> = fs::read_dir(&dir)
        .expect("fixtures directory")
        .map(|entry| entry.expect("entry").path())
        .filter(|path| path.extension().is_some_and(|ext| ext == "json"))
        .map(|path| {
            let text = fs::read_to_string(&path).expect("read fixture");
            let name = path
                .file_stem()
                .expect("stem")
                .to_string_lossy()
                .into_owned();
            (name, serde_json::from_str(&text).expect("fixture is json"))
        })
        .collect();
    found.sort_by(|a, b| a.0.cmp(&b.0));
    found
}

fn variant(parsed: &AdperfContract) -> String {
    let text = format!("{parsed:?}");
    text.split('(').next().expect("variant").to_string()
}

#[test]
fn every_committed_fixture_parses_and_writes_back_unchanged() {
    let all = fixtures();
    assert!(all.len() >= 27, "found only {} fixtures", all.len());
    for (name, original) in all {
        let parsed: AdperfContract = serde_json::from_value(original.clone())
            .unwrap_or_else(|e| panic!("{name} does not parse: {e}"));
        let written = serde_json::to_value(&parsed).expect("serialize");
        assert_eq!(written, original, "{name} changed in a round trip");
    }
}

#[test]
fn the_job_states_and_the_empty_state_land_on_their_own_types() {
    let expect = [
        ("state_computing", "Computing"),
        ("state_stale", "StaleAnswer"),
        ("state_failed", "Failed"),
        ("home_no_uploads", "Empty"),
        ("home_ready", "HomePayload"),
        ("decision_approved", "DecisionAnswer"),
        ("decision_already_recorded", "DecisionAnswer"),
        ("why_calibrated", "ExplainPayload"),
        ("upload_preview_clean", "UploadPreview"),
    ];
    let all = fixtures();
    for (name, want) in expect {
        let (_, value) = all.iter().find(|(n, _)| n == name).expect(name);
        let parsed: AdperfContract = serde_json::from_value(value.clone()).expect("parse");
        assert_eq!(variant(&parsed), want, "{name}");
    }
}

#[test]
fn each_envelope_the_service_and_the_engine_send_lands_on_its_own_type() {
    let expect = [
        ("hello", "HelloPayload"),
        ("version", "VersionPayload"),
        ("jobs", "JobsPayload"),
        ("events", "EventsPayload"),
        ("upload_committed", "UploadCommitted"),
        ("run_ready", "RunPayload"),
        ("readiness_early", "CapabilitiesPayload"),
        ("uploads_ready", "UploadsPayload"),
    ];
    let all = fixtures();
    for (name, want) in expect {
        let (_, value) = all.iter().find(|(n, _)| n == name).expect(name);
        let parsed: AdperfContract = serde_json::from_value(value.clone()).expect("parse");
        assert_eq!(variant(&parsed), want, "{name}");
    }
}

#[test]
fn readers_ignore_fields_they_do_not_know() {
    let all = fixtures();
    let (_, original) = all
        .iter()
        .find(|(n, _)| n == "state_failed")
        .expect("fixture");
    let mut extended = original.clone();
    extended["added_later"] = json!(1);
    extended["data"]["job"]["added_later"] = json!({"any": "thing"});
    let parsed: AdperfContract = serde_json::from_value(extended).expect("tolerant read");
    assert_eq!(serde_json::to_value(&parsed).expect("write"), *original);
}

#[test]
fn a_reply_missing_a_required_field_is_refused() {
    let all = fixtures();
    let (_, original) = all
        .iter()
        .find(|(n, _)| n == "state_failed")
        .expect("fixture");
    let mut broken = original.clone();
    broken["data"]["job"]
        .as_object_mut()
        .expect("job")
        .remove("id");
    assert!(serde_json::from_value::<AdperfContract>(broken).is_err());
}

#[test]
fn a_finished_job_keeps_its_result() {
    let all = fixtures();
    let (_, rec) = all
        .iter()
        .find(|(n, _)| n == "decision_approved")
        .expect("fixture");
    let (_, failed) = all
        .iter()
        .find(|(n, _)| n == "state_failed")
        .expect("fixture");
    let mut finished = failed.clone();
    finished["command"] = json!("decide");
    finished["data"] = json!({
        "id": "j1",
        "kind": "decide",
        "state": "done",
        "say": {"code": "job.done", "text": "Done."},
        "result": rec,
    });
    let parsed: AdperfContract = serde_json::from_value(finished.clone()).expect("parse");
    assert_eq!(variant(&parsed), "FinishedJob");
    assert_eq!(serde_json::to_value(&parsed).expect("write"), finished);
}
