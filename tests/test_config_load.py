from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adperf.config import load_settings
from adperf.contract.types import Code
from adperf.errors import STEPS, NextStepKind, Refusal

BAD = [
    ("ADPERF_SERVICE_IDLE_SECONDS", "-5", "service_idle_seconds"),
    ("ADPERF_SERVICE_IDLE_SECONDS", "nan", "service_idle_seconds"),
    ("ADPERF_SERVICE_IDLE_SECONDS", "inf", "service_idle_seconds"),
    ("ADPERF_SERVICE_IDLE_SECONDS", "soon", "service_idle_seconds"),
    ("ADPERF_RATE_LIMIT_PER_SEC", "0", "rate_limit_per_sec"),
    ("ADPERF_RATE_LIMIT_PER_SEC", "fast", "rate_limit_per_sec"),
    ("ADPERF_RATE_LIMIT_BURST", "0", "rate_limit_burst"),
    ("ADPERF_MAX_RETRIES", "-1", "max_retries"),
    ("ADPERF_MAX_RETRIES", "many", "max_retries"),
    ("ADPERF_HTTP_TIMEOUT", "-1", "http_timeout"),
    ("ADPERF_HTTP_TIMEOUT", "nan", "http_timeout"),
    ("ADPERF_BACKOFF_BASE", "-1", "backoff_base"),
    ("ADPERF_CACHE_TTL_HOURS", "-1", "cache_ttl_hours"),
    ("ADPERF_SERVICE_ORIGINS", "http://a.example", "service_origins"),
    ("ADPERF_SERVICE_ORIGINS", "", "service_origins"),
    ("ADPERF_SERVICE_ORIGINS", '["*"]', "service_origins"),
    ("ADPERF_SERVICE_ORIGINS", "[1, 2]", "service_origins"),
    ("ADPERF_CONTACT", "a@b\r\nX-Evil: 1", "contact"),
    ("ADPERF_USER_AGENT", "agent\r\nX-Evil: 1", "user_agent"),
]


@pytest.fixture
def clean(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    for key in [k for k in os.environ if k.startswith("ADPERF_")]:
        monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.parametrize(("name", "value", "field"), BAD)
def test_a_bad_value_is_config_invalid_and_names_its_variable(
    clean: Path, monkeypatch: pytest.MonkeyPatch, name: str, value: str, field: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(Refusal) as caught:
        load_settings()
    refusal = caught.value
    assert refusal.code is Code.config_invalid and refusal.field == field
    assert str(refusal).startswith(f"ADPERF_{field.upper()} ")
    assert refusal.next_steps == (STEPS[NextStepKind.fix_setting],)
    assert "Traceback" not in str(refusal) and "ValidationError" not in str(refusal)


def test_a_backoff_ceiling_below_the_base_is_refused(
    clean: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADPERF_BACKOFF_BASE", "100")
    monkeypatch.setenv("ADPERF_BACKOFF_MAX", "1")
    with pytest.raises(Refusal) as caught:
        load_settings()
    assert caught.value.field == "backoff_max"


def test_two_bad_values_give_one_line_each(clean: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADPERF_MAX_RETRIES", "many")
    monkeypatch.setenv("ADPERF_HTTP_TIMEOUT", "-1")
    with pytest.raises(Refusal) as caught:
        load_settings()
    lines = str(caught.value).splitlines()
    assert len(lines) == 2
    assert {line.split(" ")[0] for line in lines} == {"ADPERF_MAX_RETRIES", "ADPERF_HTTP_TIMEOUT"}


def test_good_values_load(clean: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADPERF_SERVICE_ORIGINS", '["http://localhost:1420", "tauri://localhost"]')
    monkeypatch.setenv("ADPERF_SERVICE_IDLE_SECONDS", "30")
    loaded = load_settings()
    assert loaded.service_origins == ["http://localhost:1420", "tauri://localhost"]
    assert loaded.service_idle_seconds == 30.0


@pytest.mark.parametrize("name", ["ADPERF_DATA_DIR", "ADPERF_SERVICE_DIR"])
def test_a_folder_setting_that_is_a_file_is_refused(
    clean: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    plain = clean / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    monkeypatch.setenv(name, str(plain))
    with pytest.raises(Refusal) as caught:
        load_settings()
    assert caught.value.field == name.removeprefix("ADPERF_").lower()
    assert "is a file" in str(caught.value)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ADPERF_LEDGER_PATH", "{base}"),
        ("ADPERF_WAREHOUSE_PATH", "{base}"),
        ("ADPERF_LEDGER_PATH", "{file}/ledger.duckdb"),
    ],
)
def test_a_file_setting_that_is_a_folder_or_sits_under_a_file_is_refused(
    clean: Path, monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    plain = clean / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    monkeypatch.setenv(name, value.replace("{base}", str(clean)).replace("{file}", str(plain)))
    with pytest.raises(Refusal) as caught:
        load_settings()
    assert caught.value.code is Code.config_invalid
    assert caught.value.field == name.removeprefix("ADPERF_").lower()


@pytest.mark.skipif(os.name != "nt", reason="Windows file names")
@pytest.mark.parametrize("value", ["a<b>c|d", " ", "CON", "name."])
def test_a_data_folder_name_windows_cannot_make_is_refused(
    clean: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("ADPERF_DATA_DIR", value)
    with pytest.raises(Refusal) as caught:
        load_settings()
    assert caught.value.field == "data_dir"


@pytest.mark.parametrize("blob", [b"ADPERF_DATA_DIR=\xff\xfe\n", bytes(range(256))])
def test_a_dotenv_file_that_is_not_text_is_config_invalid(clean: Path, blob: bytes) -> None:
    (clean / ".env").write_bytes(blob)
    with pytest.raises(Refusal) as caught:
        load_settings()
    assert caught.value.code is Code.config_invalid


def run_engine(clean: Path, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    environment = {k: v for k, v in os.environ.items() if not k.startswith("ADPERF_")}
    environment.update(env)
    return subprocess.run(
        [sys.executable, "-m", "adperf.commands", *args],
        cwd=clean,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_a_command_with_a_bad_setting_prints_one_error_line_and_exits_1(clean: Path) -> None:
    done = run_engine(clean, "init", ADPERF_SERVICE_IDLE_SECONDS="soon")
    assert done.returncode == 1 and done.stdout == ""
    assert done.stderr.startswith("error: ADPERF_SERVICE_IDLE_SECONDS must be")
    assert "Traceback" not in done.stderr


def test_a_command_with_a_bad_setting_prints_the_refusal_envelope_with_json(clean: Path) -> None:
    done = run_engine(clean, "service", "status", "--json", ADPERF_MAX_RETRIES="many")
    assert done.returncode == 1 and done.stderr == ""
    body = json.loads(done.stdout)
    assert body["data"]["kind"] == "config_invalid"
    assert body["data"]["code"] == "env.config_invalid"
    assert body["data"]["field"] == "max_retries"
    assert body["data"]["next_steps"][0]["label"] == STEPS[NextStepKind.fix_setting].label


def test_a_command_with_a_data_dir_that_is_a_file_is_refused_not_crashed(clean: Path) -> None:
    plain = clean / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    done = run_engine(clean, "init", ADPERF_DATA_DIR=str(plain))
    assert done.returncode == 1
    assert "is a file" in done.stderr and "Traceback" not in done.stderr
