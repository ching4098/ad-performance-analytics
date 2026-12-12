from __future__ import annotations

import re
from datetime import date

import pandas as pd
import pytest

from adperf import engine
from adperf.contract.types import Code
from adperf.errors import Refusal
from tests.synthetic import day, day_exports, ingest_day

MARCH = {d: date(2026, 3, d) for d in range(1, 31)}
EXPORT = (
    "Day,Campaign name,Impressions,Link clicks,Amount spent,Purchases\n"
    "2026-03-01,Spring,1000,50,100,5\n"
    "2026-03-02,Spring,1200,60,110,7\n"
)


def _one_cell(conversions: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": [MARCH[1]],
            "campaign_id": ["c1"],
            "clicks": [100.0],
            "conversions": [conversions],
        }
    )


def _upload(ledger, conversions: float, known: date) -> str:
    return engine.ingest_rows(
        ledger,
        _one_cell(conversions),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=known,
        source_file=f"x_{known}.csv",
    ).upload_id


def _cell(ledger, as_of: date) -> list[tuple]:
    return ledger.execute(
        "SELECT segment, conversions FROM engine.delivery_as_of(?) ORDER BY segment", [as_of]
    ).fetchall()


def _seen(ledger, as_of: date) -> set[str]:
    rows = ledger.execute("SELECT DISTINCT upload_id FROM engine.observations(?)", [as_of])
    return {u for (u,) in rows.fetchall()}


def _state(ledger, days: tuple[date, ...]) -> tuple:
    return (
        ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone(),
        ledger.execute("SELECT * FROM engine.uploads ORDER BY upload_id").fetchall(),
        ledger.execute("SELECT upload_id, event FROM engine.upload_events ORDER BY seq").fetchall(),
        tuple(
            ledger.execute(
                "SELECT * EXCLUDE (_loaded_at) FROM engine.observations(?) ORDER BY ALL", [d]
            ).fetchall()
            for d in days
        ),
    )


def _uploads_on(ledger, known: date) -> list[str]:
    return [u.upload_id for u in engine.uploads_view(ledger).data.uploads if u.known_at == known]


def test_a_retracted_upload_leaves_the_dated_view_from_its_day_on_and_not_before(ledger):
    first, second, third = (
        _upload(ledger, 4, MARCH[2]),
        _upload(ledger, 9, MARCH[5]),
        _upload(ledger, 12, MARCH[9]),
    )

    assert engine.retract_upload(ledger, third, today=MARCH[12]) == "retracted"

    assert _cell(ledger, MARCH[11]) == [("", 12.0)]
    assert _cell(ledger, MARCH[12]) == [("", 9.0)]
    assert _cell(ledger, MARCH[30]) == [("", 9.0)]
    assert _seen(ledger, MARCH[11]) == {first, second, third}
    assert _seen(ledger, MARCH[12]) == _seen(ledger, MARCH[30]) == {first, second}
    assert ledger.execute("SELECT count(*) FROM raw.upload_delivery").fetchone() == (3,)


def test_an_uploads_state_on_a_day_is_its_last_event_dated_on_or_before_that_day(ledger):
    upload = _upload(ledger, 4, MARCH[2])
    engine.retract_upload(ledger, upload, today=MARCH[12])
    engine.ingest_rows(
        ledger,
        _one_cell(4),
        platform="generic",
        breakdown=engine.TOTAL,
        known_at=MARCH[2],
        source_file="x.csv",
        today=MARCH[20],
    )

    states = {d: engine.upload_state(ledger, upload, on=MARCH[d]) for d in (2, 11, 12, 19, 20)}

    assert states == {
        2: "live",
        11: "live",
        12: "retracted",
        19: "retracted",
        20: "live",
    }
    assert engine.upload_state(ledger, upload) == "live"
    assert engine.upload_state(ledger, "0" * 16) is None


def test_a_retract_run_twice_leaves_one_ledger_state_and_says_already_retracted(ledger):
    _upload(ledger, 4, MARCH[2])
    upload = _upload(ledger, 9, MARCH[5])
    days = (MARCH[5], MARCH[12], MARCH[30])

    assert engine.retract_upload(ledger, upload, today=MARCH[12]) == "retracted"
    once = _state(ledger, days)
    assert engine.retract_upload(ledger, upload, today=MARCH[12]) == "already_retracted"
    assert engine.retract_upload(ledger, upload, today=MARCH[14]) == "already_retracted"

    assert _state(ledger, days) == once
    assert len(once[2]) == 1


def test_retracting_an_unknown_upload_is_refused_and_writes_nothing(ledger):
    _upload(ledger, 4, MARCH[2])

    with pytest.raises(Refusal) as refused:
        engine.retract_upload(ledger, "0" * 16, today=MARCH[12])

    assert refused.value.code is Code.unknown_upload
    assert ledger.execute("SELECT count(*) FROM engine.upload_events").fetchone() == (0,)


def test_a_reupload_of_a_retracted_file_restores_it_without_writing_a_row(ledger, tmp_path):
    export = tmp_path / "spring.csv"
    export.write_text(EXPORT, encoding="utf-8")

    def prepared(today: date) -> engine.PreparedUpload:
        return engine.prepare_upload(export, platform="meta", known_at=MARCH[3], today=today)

    written = engine.commit_upload(ledger, prepared(MARCH[3]))
    days = (MARCH[3], MARCH[13], MARCH[30])
    before = _state(ledger, days)
    assert engine.retract_upload(ledger, written.upload_id, today=MARCH[12]) == "retracted"
    assert not engine.is_loaded(ledger, written.upload_id)

    again = engine.commit_upload(ledger, prepared(MARCH[15]))

    assert again.upload_id == written.upload_id
    assert (again.rows, again.restored) == (0, True)
    assert engine.is_loaded(ledger, written.upload_id)
    assert written.upload_id not in _seen(ledger, MARCH[13])
    assert written.upload_id in _seen(ledger, MARCH[15])
    after = _state(ledger, days)
    assert after[:2] == before[:2]
    assert after[3][0] == before[3][0] and after[3][2] == before[3][2]
    assert after[2] == [(written.upload_id, "retracted"), (written.upload_id, "restored")]
    third = engine.commit_upload(ledger, prepared(MARCH[16]))
    assert (third.rows, third.restored) == (0, False)
    assert _state(ledger, days) == after


@pytest.fixture
def filled(ledger):
    for d in range(10):
        ingest_day(ledger, d)
    return ledger


@pytest.fixture
def computes(monkeypatch):
    calls: list[str] = []
    real = engine.run

    def counting(*args, **kwargs):
        calls.append("run")
        return real(*args, **kwargs)

    monkeypatch.setattr("adperf.engine._answers.run", counting)
    return calls


def _fresh(ledger, as_of: date) -> str:
    ledger.execute("DELETE FROM engine.answers")
    return _no_new(engine.answer_run(ledger, as_of=as_of))


def _no_new(env) -> str:
    return env.model_copy(
        update={"data": env.data.model_copy(update={"newly_logged": 0})}
    ).model_dump_json()


def _reupload(ledger, d: int) -> list[engine.UploadReport]:
    return [
        engine.ingest_rows(
            ledger,
            s.frame,
            platform=s.platform,
            breakdown=s.breakdown,
            known_at=s.known_at,
            source_file=s.source_file,
            today=day(13),
        )
        for s in day_exports(d)
    ]


def test_time_travel_and_the_answer_cache_agree_after_a_retract_its_repeat_and_a_reupload(
    filled, computes
):
    early, late = day(9), day(11)
    before = engine.answer_run(filled, as_of=early)
    late_before = engine.answer_run(filled, as_of=late)
    day_nine = _uploads_on(filled, early)
    assert len(day_nine) == 2
    everything = _seen(filled, late)

    for upload in day_nine:
        engine.retract_upload(filled, upload, today=day(10))
    runs = len(computes)
    assert _no_new(engine.answer_run(filled, as_of=early)) == _no_new(before)
    assert len(computes) == runs, "an answer for a day before the retract keeps its cache entry"
    retracted = engine.answer_run(filled, as_of=late)
    assert len(computes) == runs + 1
    assert _no_new(retracted) != _no_new(late_before)
    assert _seen(filled, late) == everything - set(day_nine)
    assert _no_new(retracted) == _fresh(filled, late)
    assert engine.latest_upload_day(filled) == day(10)

    for upload in day_nine:
        assert engine.retract_upload(filled, upload, today=day(12)) == "already_retracted"
    runs = len(computes)
    assert _no_new(engine.answer_run(filled, as_of=late)) == _no_new(retracted)
    assert len(computes) == runs, "a repeated retract changes nothing, so the cache stands"

    assert all(r.restored and r.rows == 0 for r in _reupload(filled, 9))
    assert _no_new(engine.answer_run(filled, as_of=late)) == _fresh(filled, late)
    restored = engine.answer_run(filled, as_of=day(13))
    assert _seen(filled, day(12)) == everything - set(day_nine)
    assert _seen(filled, day(13)) == everything
    assert _no_new(restored) == _fresh(filled, day(13))
    assert _no_new(engine.answer_run(filled, as_of=early)) == _no_new(before)
    assert engine.answer_run(filled).as_of == day(13)


LATE_FROM_DAY_8 = {"late": 2.0, "late_from": 8}


def test_the_track_record_for_every_day_before_the_retract_day_is_unchanged(ledger):
    for d in range(26):
        ingest_day(ledger, d, **LATE_FROM_DAY_8)
        engine.run(ledger, as_of=day(d))
    record = {d: engine.track_record(ledger, as_of=day(d)) for d in range(26)}
    assert sum(r.n for r in record[25]) > 0
    retract_day = 26

    for upload in _uploads_on(ledger, day(10)):
        engine.retract_upload(ledger, upload, today=day(retract_day))

    for d in range(retract_day):
        assert engine.track_record(ledger, as_of=day(d)) == record[d], d
    after = engine.track_record(ledger, as_of=day(retract_day))
    assert after != record[25], "the retract moves the outcomes the day-10 upload resolved"
    ledger.execute("DELETE FROM engine.score_memo")
    assert engine.track_record(ledger, as_of=day(retract_day)) == after
    for d in (10, 18, 25):
        assert engine.track_record(ledger, as_of=day(d)) == record[d], d


def _reason_codes(env) -> set[str]:
    return {
        r.code
        for row in env.data.capabilities
        if row.availability.state == "unavailable"
        for r in row.availability.reasons
    }


def test_every_date_uploaded_once_counts_only_live_uploads(ledger):
    ingest_day(ledger, 0)
    ingest_day(ledger, 1)
    assert "single_upload" not in _reason_codes(engine.answer_capabilities(ledger, as_of=day(1)))

    for upload in _uploads_on(ledger, day(1)):
        engine.retract_upload(ledger, upload, today=day(2))

    assert "single_upload" not in _reason_codes(engine.answer_capabilities(ledger, as_of=day(1)))
    assert "single_upload" in _reason_codes(engine.answer_capabilities(ledger, as_of=day(2)))
    assert "single_upload" in _reason_codes(engine.answer_capabilities(ledger))


def test_the_uploads_list_and_the_sources_of_an_answer_show_each_uploads_state(filled):
    run = engine.run(filled, as_of=day(9))
    retracted = set(_uploads_on(filled, day(9)))
    for upload in retracted:
        engine.retract_upload(filled, upload, today=day(10))

    listed = engine.uploads_view(filled).data.uploads
    assert {u.upload_id: u.state for u in listed} == {
        u.upload_id: "retracted" if u.upload_id in retracted else "live" for u in listed
    }
    assert len(listed) == 20
    estimate = next(e for e in run.estimates if retracted & set(e.finding.evidence.upload_ids))
    sources = engine.explain_view(filled, estimate.estimate_id).data.sources
    assert {s.state for s in sources if s.upload_id in retracted} == {"retracted"}


def test_engine_queries_read_delivery_rows_only_through_the_dated_view():
    from pathlib import Path

    engine_dir = Path(engine.__file__).parent
    text = {p.name: p.read_text(encoding="utf-8") for p in engine_dir.glob("*.py")}
    undated = {n: t.count("engine.delivery_rows") for n, t in text.items() if "delivery_rows" in t}
    bare = [n for n, t in text.items() if re.search(r"engine\.observations(?!\()", t)]

    assert undated == {"_ledger.py": 3}
    assert bare == ["_ledger.py"]
