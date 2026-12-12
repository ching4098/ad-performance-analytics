from __future__ import annotations

import errno
import os
import stat
import subprocess
import sys
from datetime import date
from importlib import import_module
from pathlib import Path

import duckdb
import pytest

from adperf import engine
from adperf.backend import Local
from adperf.config import Settings, get_settings
from adperf.contract.types import Code
from adperf.errors import STEPS, NextStepKind, Refusal
from adperf.ledger import Mode, open_ledger
from adperf.ledger_faults import refusal_for
from tests.synthetic import day_exports, ingest_day

_ledger = import_module("adperf.engine._ledger")

SRC = Path(__file__).resolve().parents[1] / "src" / "adperf"
HELD = (
    "import duckdb,sys,time\n"
    "c=duckdb.connect(sys.argv[1])\nprint('held',flush=True)\ntime.sleep(300)"
)


def seeded_bytes(settings: Settings) -> bytes:
    con = open_ledger(settings, Mode.read).con
    ingest_day(con, 0)
    con.close()
    return settings.ledger.read_bytes()


def put(settings: Settings, blob: bytes) -> Path:
    settings.ledger.parent.mkdir(parents=True, exist_ok=True)
    settings.ledger.write_bytes(blob)
    return settings.ledger


def refused(settings: Settings, mode: Mode = Mode.read) -> Refusal:
    with pytest.raises(Refusal) as caught:
        open_ledger(settings, mode)
    return caught.value


def test_a_missing_ledger_in_a_folder_adperf_can_make_is_created_empty(settings: Settings) -> None:
    assert not settings.ledger.exists()
    opened = open_ledger(settings, Mode.read)
    opened.close()
    assert settings.ledger.exists()
    assert opened.path == settings.ledger.resolve()


def test_a_data_folder_that_is_a_file_is_ledger_missing_with_the_writable_step(
    tmp_path: Path, settings: Settings
) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    moved = settings.model_copy(update={"ledger_path": blocker / "ledger.duckdb"})
    refusal = refused(moved)
    assert refusal.code is Code.ledger_missing
    assert refusal.next_steps == (STEPS[NextStepKind.make_writable],)
    assert blocker.read_text(encoding="utf-8") == "x"


@pytest.mark.parametrize(
    "damage",
    [
        pytest.param(lambda blob: b"", id="zero_bytes"),
        pytest.param(lambda blob: bytes(range(256)) * 32, id="noise"),
        pytest.param(lambda blob: b"SQLite format 3\x00" + bytes(100), id="sqlite"),
        pytest.param(lambda blob: blob[:4096], id="cut_to_the_header"),
    ],
)
def test_a_damaged_ledger_file_is_ledger_corrupt_and_is_left_exactly_as_it_was(
    settings: Settings, damage
) -> None:
    broken = damage(seeded_bytes(settings))
    put(settings, broken)
    refusal = refused(settings)
    assert refusal.code is Code.ledger_corrupt
    assert str(settings.raw_dir / "upload_csv") in str(refusal)
    assert refusal.next_steps == (STEPS[NextStepKind.move_ledger_aside],)
    assert settings.ledger.read_bytes() == broken


def test_a_ledger_cut_inside_its_data_pages_is_refused_when_it_opens(settings: Settings) -> None:
    first = open_ledger(settings, Mode.read)
    first.con.execute(
        "CREATE TABLE engine.padding AS SELECT range AS i, repeat('x', 200) AS s FROM range(400000)"
    )
    first.close()
    whole = settings.ledger.read_bytes()
    settings.ledger.write_bytes(whole[: len(whole) // 3])
    assert refused(settings).code is Code.ledger_corrupt


def test_a_folder_where_the_ledger_belongs_is_ledger_corrupt(settings: Settings) -> None:
    settings.ledger.mkdir(parents=True)
    assert refused(settings).code is Code.ledger_corrupt
    assert settings.ledger.is_dir()


def test_a_ledger_from_an_older_shape_or_another_program_is_ledger_corrupt(
    settings: Settings,
) -> None:
    settings.ledger.parent.mkdir(parents=True)
    old = duckdb.connect(str(settings.ledger))
    old.execute("CREATE SCHEMA engine")
    old.execute("CREATE TABLE engine.uploads (upload_id VARCHAR)")
    old.close()
    assert refused(settings).code is Code.ledger_corrupt
    settings.ledger.unlink()
    other = duckdb.connect(str(settings.ledger))
    other.execute("CREATE TABLE unrelated (a INTEGER)")
    other.close()
    assert refused(settings).code is Code.ledger_corrupt


def test_a_read_only_ledger_file_is_ledger_read_only(settings: Settings) -> None:
    target = put(settings, seeded_bytes(settings))
    os.chmod(target, stat.S_IREAD)
    try:
        refusal = refused(settings)
    finally:
        os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
    assert refusal.code is Code.ledger_read_only
    assert refusal.next_steps == (STEPS[NextStepKind.make_writable],)


def test_a_ledger_held_by_another_process_is_ledger_locked_with_the_stop_step(
    settings: Settings,
) -> None:
    target = put(settings, seeded_bytes(settings))
    proc = subprocess.Popen(
        [sys.executable, "-c", HELD, str(target)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )
    try:
        assert proc.stdout is not None
        proc.stdout.readline()
        refusal = refused(settings)
    finally:
        proc.kill()
        proc.wait()
    assert refusal.code is Code.ledger_locked
    assert refusal.status == 503
    assert refusal.next_steps == (STEPS[NextStepKind.stop_service],)
    assert "adperf service stop" in str(refusal)


def test_two_writers_in_one_process_give_ledger_locked_and_the_next_one_succeeds(
    settings: Settings,
) -> None:
    first = open_ledger(settings, Mode.write)
    try:
        assert refused(settings, Mode.write).code is Code.ledger_locked
        open_ledger(settings, Mode.read).close()
    finally:
        first.close()
    open_ledger(settings, Mode.write).close()


def test_a_writer_that_fails_to_open_does_not_keep_the_claim(settings: Settings) -> None:
    put(settings, b"")
    assert refused(settings, Mode.write).code is Code.ledger_corrupt
    settings.ledger.unlink()
    open_ledger(settings, Mode.write).close()


@pytest.mark.parametrize(
    ("raised", "code"),
    [
        (duckdb.IOException("IO Error: No space left on device"), Code.ledger_full),
        (duckdb.IOException("IO Error: There is not enough space on the disk"), Code.ledger_full),
        (OSError(errno.ENOSPC, "No space left on device"), Code.ledger_full),
        (duckdb.IOException("IO Error: Cannot open file: Access is denied"), Code.ledger_read_only),
        (PermissionError(errno.EACCES, "denied"), Code.ledger_read_only),
        (OSError(errno.EROFS, "read-only file system"), Code.ledger_read_only),
        (duckdb.IOException("IO Error: Could not set lock on file"), Code.ledger_locked),
    ],
)
def test_the_classifier_names_each_fault_and_leaves_the_rest_alone(
    raised: BaseException, code: Code
) -> None:
    fault = refusal_for(raised, Path("ledger.duckdb"))
    assert fault is not None and fault.code is code
    assert refusal_for(ValueError("x")) is None
    assert refusal_for(duckdb.BinderException("Binder Error: something else")) is None


def test_a_full_disk_during_an_in_process_write_is_ledger_full_and_leaves_no_partial_rows(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(Refusal) as caught, Local(lambda text: None).ledger(write=True) as con:
        con.execute("SELECT 1")
        raise OSError(errno.ENOSPC, "No space left on device")
    assert caught.value.code is Code.ledger_full
    assert caught.value.next_steps == (STEPS[NextStepKind.free_space],)
    open_ledger(settings, Mode.write).close()


def test_an_unreadable_page_in_the_middle_of_a_read_is_ledger_corrupt(settings: Settings) -> None:
    with pytest.raises(Refusal) as caught, Local(lambda text: None).ledger() as con:
        con.execute("SELECT 1")
        raise duckdb.IOException("IO Error: Could not read all bytes from file")
    assert caught.value.code is Code.ledger_corrupt


def test_a_duckdb_error_that_is_not_a_known_state_is_not_mistaken_for_one(
    settings: Settings,
) -> None:
    with pytest.raises(duckdb.Error), Local(lambda text: None).ledger() as con:
        con.execute("SELECT * FROM no_such_table")


def test_duckdb_message_text_is_read_in_one_module_only() -> None:
    markers = ("already open in", "being used by another process", "Could not set lock")
    offenders = [
        path.name
        for path in SRC.rglob("*.py")
        if path.name != "ledger_faults.py"
        and any(marker in path.read_text(encoding="utf-8") for marker in markers)
    ]
    assert offenders == []


def _prepared(settings: Settings):
    export = day_exports(0)[0]
    return engine._ingest._normalise(
        export.frame,
        platform=export.platform,
        breakdown=export.breakdown,
        known_at=export.known_at,
        source_file=export.source_file,
        today=export.known_at,
    )


def test_the_archive_is_written_under_a_temporary_name_and_renamed(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepared(settings)
    prepared = prepared.__class__(**{**prepared.__dict__, "raw": b"a,b\n1,2\n"})
    seen: list[str] = []
    real = os.replace

    def watch(source, target):
        seen.append(Path(source).name)
        assert not Path(target).exists()
        real(source, target)

    monkeypatch.setattr(os, "replace", watch)
    opened = open_ledger(settings, Mode.write)
    try:
        engine.commit_upload(opened.con, prepared, today=date(2026, 1, 5))
    finally:
        opened.close()
    archive = next((settings.raw_dir / "upload_csv").rglob("originals"))
    kept = sorted(p.name for p in archive.iterdir())
    assert len(kept) == 1 and not kept[0].endswith(".part")
    assert seen and seen[0].endswith(".part")
    assert (archive / kept[0]).read_bytes() == b"a,b\n1,2\n"


def test_a_failed_archive_write_leaves_neither_a_partial_nor_a_ledger_row(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepared(settings)
    prepared = prepared.__class__(**{**prepared.__dict__, "raw": b"a,b\n1,2\n"})

    def full(source, target):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "replace", full)
    opened = open_ledger(settings, Mode.write)
    try:
        with pytest.raises(OSError):
            engine.commit_upload(opened.con, prepared, today=date(2026, 1, 5))
        assert engine.is_loaded(opened.con, prepared.upload_id) is False
    finally:
        opened.close()
    archive = next((settings.raw_dir / "upload_csv").rglob("originals"))
    assert list(archive.iterdir()) == []


def test_a_primary_key_conflict_from_a_second_commit_of_the_same_bytes_is_already_loaded(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepared(settings)
    real = _ledger.append_upload

    def lose_the_race(con, **kwargs):
        real(con, **kwargs)
        raise duckdb.ConstraintException("Constraint Error: Duplicate key upload_id")

    monkeypatch.setattr(_ledger, "append_upload", lose_the_race)
    opened = open_ledger(settings, Mode.write)
    try:
        report = engine.commit_upload(opened.con, prepared, today=date(2026, 1, 5))
        assert report.rows == 0 and not report.restored
        assert engine.is_loaded(opened.con, prepared.upload_id)
        view = engine.upload_committed_view(report)
    finally:
        opened.close()
    assert view.data.already_loaded is True


def test_a_constraint_error_on_an_upload_that_is_not_loaded_is_not_hidden(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepared(settings)

    def refuse_always(con, **kwargs):
        raise duckdb.ConstraintException("Constraint Error: something else")

    monkeypatch.setattr(_ledger, "append_upload", refuse_always)
    opened = open_ledger(settings, Mode.write)
    try:
        with pytest.raises(duckdb.ConstraintException):
            engine.commit_upload(opened.con, prepared, today=date(2026, 1, 5))
    finally:
        opened.close()


def test_every_ledger_refusal_carries_a_step_and_an_environment_code() -> None:
    for code in (
        Code.ledger_missing,
        Code.ledger_corrupt,
        Code.ledger_locked,
        Code.ledger_read_only,
        Code.ledger_full,
    ):
        refusal = Refusal(code, "x")
        assert refusal.say.code == f"env.{code}"
        assert refusal.next_steps and refusal.next_steps[0].label


def test_get_settings_still_builds_after_a_failed_load(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("ADPERF_MAX_RETRIES", "many")
    with pytest.raises(Refusal):
        get_settings()
    monkeypatch.delenv("ADPERF_MAX_RETRIES")
    assert get_settings().max_retries == 4
