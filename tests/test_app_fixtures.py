from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

from adperf.config import Settings
from adperf.service import state

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "app" / "crates" / "adperf-client" / "tests" / "fixtures" / "service_dir.json"
HOST = "windows" if sys.platform == "win32" else "posix"
CASES = [
    c for c in json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"] if c["platform"] == HOST
]


def same_payload(a: object, b: object) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-15)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_payload(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_payload(x, y) for x, y in zip(a, b, strict=True))
    return type(a) is type(b) and a == b


def test_payloads_differing_only_in_the_last_float_digit_are_the_same():
    assert same_payload({"lo": [0.049336349068414644]}, {"lo": [0.04933634906841463]})
    assert not same_payload({"lo": 0.0493}, {"lo": 0.0494})
    assert not same_payload({"n": 1}, {"n": 1.0})


def test_the_fixture_has_cases_for_this_platform():
    assert CASES


@pytest.mark.parametrize("case", CASES, ids=[c["input"] for c in CASES])
def test_python_still_agrees_with_the_fixture_the_rust_shell_checks(case):
    settings = Settings(ledger_path=Path(case["input"]), service_dir=None)
    assert str(settings.ledger.resolve()) == case["resolved"]
    assert state.state_dir(settings).name == case["digest"]


APP_FIXTURES = ROOT / "app" / "fixtures"


@pytest.fixture(scope="module")
def built() -> dict[str, dict]:
    from scripts import app_fixtures

    return app_fixtures.build_all()


def committed(name: str) -> dict:
    return json.loads((APP_FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def test_the_committed_web_fixtures_are_what_the_real_service_serves_now(built):
    assert built.keys() >= {
        "home_ready",
        "brief_ready",
        "home_no_uploads",
        "uploads_ready",
        "uploads_no_uploads",
        "run_ready",
        "home_no_totals",
        "brief_followups",
        "brief_decided",
        "changes_shift",
        "changes_too_early",
        "campaign_early",
        "segments_clear",
        "segments_too_close",
        "segments_thin",
        "segments_alone",
        "track_record_scored",
        "track_record_empty",
        "readiness_early",
        "why_uncalibrated",
        "why_calibrated",
    }
    for name, payload in built.items():
        assert same_payload(committed(name), payload), name


def test_the_brief_fixtures_cover_items_and_follow_ups(built):
    ready, follow = (built[n]["data"] for n in ("brief_ready", "brief_followups"))
    assert ready["items"] and ready["held_back"] > 0 and ready["notes"]
    assert follow["follow_ups"] and all(i["verdict"] == "pending" for i in follow["items"])


def test_the_decided_brief_fixture_lists_what_was_decided_apart_from_the_items(built):
    data = built["brief_decided"]["data"]
    assert data["decided"] and {p["verdict"] for p in data["decided"]} == {"approved"}
    decided = {p["recommendation_id"] for p in data["decided"]}
    assert data["items"] and not decided & {p["recommendation_id"] for p in data["items"]}
    assert all(not built[n]["data"]["decided"] for n in ("brief_ready", "brief_followups"))


def test_the_changes_fixtures_cover_a_real_shift_and_all_too_early(built):
    calls = {c["call"] for c in built["changes_shift"]["data"]["campaigns"]}
    assert calls == {"shift", "steady"}
    early = built["changes_too_early"]["data"]["campaigns"]
    assert early and {c["call"] for c in early} == {"too_early"}
    assert all(c["check_on"] for c in early)


def test_the_campaign_fixture_has_early_days_and_an_unavailable_30_day_forecast(built):
    data = built["campaign_early"]["data"]
    assert [g["analysis"]["params"] for g in data["horizons"]] == ["horizon=7"]
    assert data["horizons"][0]["days"]
    thirty = [u for u in data["unavailable"] if u["analysis"]["params"] == "horizon=30"]
    assert thirty and thirty[0]["reasons"][0]["next_steps"]
    (reminder,) = thirty[0]["reasons"][0]["reminders"]
    assert reminder["on"] > built["campaign_early"]["as_of"]


def test_the_segments_fixtures_cover_a_clear_lead_and_each_way_to_be_unclear(built):
    def lead(name: str) -> dict:
        return built[name]["data"]["cuts"][0]["lead"]

    assert lead("segments_clear")["state"] == "clear"
    assert {
        n: lead(n)["why"] for n in ("segments_too_close", "segments_thin", "segments_alone")
    } == {
        "segments_too_close": "too_close",
        "segments_thin": "thin",
        "segments_alone": "alone",
    }


def test_the_track_record_fixtures_hold_a_row_too_few_to_judge_and_an_empty_table(built):
    scored = built["track_record_scored"]["data"]["by_made_at"]
    assert scored["kind"] == "scored"
    codes = {r["label"]["code"] for r in scored["rows"]}
    assert "too_few_to_judge" in codes and len(codes) > 1
    assert built["track_record_empty"]["data"]["by_made_at"]["kind"] == "nothing_scored"


def test_the_readiness_fixtures_name_what_is_missing_and_its_next_step(built):
    states = {
        c["analysis"]["params"]: c["availability"]
        for c in built["readiness_early"]["data"]["capabilities"]
    }
    assert states["horizon=7"]["state"] == "supported"
    assert states["horizon=30"]["reasons"][0]["next_steps"]


def test_an_empty_ledger_is_the_typed_first_run_state(built):
    data = built["home_no_uploads"]["data"]
    assert data["state"] == "empty"
    assert data["reason"]["code"] == "no_uploads"
    assert [s["label"] for s in data["reason"]["next_steps"]] == ["Choose an export"]
    assert data["reason"]["reminders"] == []


def test_the_uploads_fixtures_list_each_upload_and_an_empty_ledger_is_the_first_run_state(built):
    listed = built["uploads_ready"]["data"]["uploads"]
    assert listed
    assert all(
        u.keys() == {"upload_id", "file", "platform", "breakdown", "known_at", "rows", "state"}
        and u["rows"] > 0
        for u in listed
    )
    assert built["uploads_no_uploads"]["data"]["state"] == "empty"


def test_a_breakdown_only_ledger_answers_home_with_no_campaigns_and_a_no_cut_reason(built):
    data = built["home_no_totals"]["data"]
    assert data["campaigns"] == []
    codes = {r["code"] for g in data["unavailable"] for r in g["reasons"]}
    assert "no_cut" in codes and "no_uploads" not in codes


def test_the_why_fixtures_cover_an_uncalibrated_and_a_calibrated_track_record(built):
    assert built["why_uncalibrated"]["data"]["track_record"]["state"] == "none"
    assert built["why_calibrated"]["data"]["track_record"]["state"] == "calibrated"
    assert built["why_calibrated"]["data"]["uploads"]
    for name in ("why_calibrated", "why_uncalibrated"):
        data = built[name]["data"]
        assert [s["upload_id"] for s in data["sources"]] == data["uploads"]
        assert all(s["file"] and s["known_at"] for s in data["sources"])


@pytest.fixture(scope="module")
def uploads() -> dict[str, dict]:
    from scripts import app_fixtures

    return app_fixtures.upload_cases()


def test_the_committed_upload_fixtures_are_what_the_real_service_serves_now(uploads):
    assert uploads.keys() == {
        "upload_preview_clean",
        "upload_preview_warning",
        "upload_preview_blocked",
        "upload_preview_mapped",
        "upload_preview_already_loaded",
        "upload_commit_queued",
        "upload_commit_done",
        "upload_committed",
        "hello",
        "jobs",
        "events",
    }
    for name, payload in uploads.items():
        assert same_payload(committed(name), payload), name


def test_the_upload_fixtures_cover_each_state_the_sheet_draws(uploads):
    data = {name: payload["data"] for name, payload in uploads.items()}
    severities = {
        name: {i["severity"] for i in d["quality"]}
        for name, d in data.items()
        if name.startswith("upload_preview")
    }
    assert "warn" in severities["upload_preview_warning"]
    assert not data["upload_preview_warning"]["blocked"]
    assert data["upload_preview_blocked"]["blocked"]
    assert "block" in severities["upload_preview_blocked"]
    assert data["upload_preview_mapped"]["breakdown"] == ["x_audience"]
    assert not data["upload_preview_mapped"]["blocked"]
    assert data["upload_preview_already_loaded"]["already_loaded"]
    assert not data["upload_preview_clean"]["already_loaded"]
    assert data["upload_commit_queued"]["state"] in ("queued", "running")
    assert data["upload_commit_done"]["state"] == "done"


def test_the_committed_version_fixture_is_what_the_engine_builds_now():
    from scripts import app_fixtures

    assert same_payload(committed("version"), app_fixtures.version_case())


def test_the_service_fixtures_hold_the_commit_job_and_its_events(uploads):
    committed_upload = uploads["upload_committed"]["data"]
    assert committed_upload["rows_written"] > 0
    assert [j["kind"] for j in uploads["jobs"]["data"]["jobs"]] == ["commit_upload"]
    kinds = [e["kind"] for e in uploads["events"]["data"]["events"]]
    assert kinds == ["job_changed"] * 3 + ["ledger_changed"]


def test_the_committed_export_csvs_are_what_the_script_writes(tmp_path):
    from scripts import app_fixtures

    for kind, path in app_fixtures.write_exports(tmp_path).items():
        assert path.read_text(encoding="utf-8") == (APP_FIXTURES / "exports" / path.name).read_text(
            encoding="utf-8"
        ), kind


def test_the_committed_state_fixtures_are_what_the_contract_models_write():
    from scripts import app_fixtures

    others = {source: committed(source) for _, _, source in app_fixtures.STALE_SCREENS.values()}
    cases = app_fixtures.state_cases(committed("home_ready"), others)
    assert cases.keys() == {
        "state_computing",
        "state_stale",
        "state_failed",
        "state_stale_changes",
        "state_stale_campaign",
        "state_stale_segments",
        "state_stale_record",
        "state_stale_data",
    }
    for name, payload in cases.items():
        assert same_payload(committed(name), payload), name
    assert cases["state_stale"]["data"]["answer"] == committed("home_ready")
    for name, (command, _, source) in app_fixtures.STALE_SCREENS.items():
        assert cases[name]["command"] == command
        assert cases[name]["data"]["answer"] == committed(source), name
