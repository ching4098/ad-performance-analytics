from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scripts import size_factor_bakeoff

ANALYSES = ("delay_forecast@horizon=7", "delay_forecast@horizon=30")
STRATA = ("age=0d", "age=1d", "age=2d")
DAYS = 10
PER_DAY = 20
TOP_LEVEL = {
    "rows",
    "per_age_seen",
    "strata",
    "all",
    "halves",
    "logged_range_mismatch",
    "logged_coverage_flips",
}


def synthetic_result() -> pd.DataFrame:
    rows = [
        {
            "as_of": day,
            "analysis": analysis,
            "stratum": stratum,
            "lo": 95.0,
            "hi": 105.0,
            "c_lo": 95.0,
            "c_hi": 105.0,
            "c_point": 100.0,
            "actual": 100.0 + (i % 12),
        }
        for analysis in ANALYSES
        for stratum in STRATA
        for day in range(DAYS)
        for i in range(PER_DAY)
    ]
    return pd.DataFrame(rows)


class SerialPool:
    def __init__(self, max_workers: int | None = None) -> None:
        self.max_workers = max_workers

    def __enter__(self) -> SerialPool:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def map(self, fn, jobs):
        return [fn(job) for job in jobs]


def run_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> dict:
    cache = tmp_path / "cache.parquet"
    cache.write_bytes(b"")
    out = tmp_path / "result.json"
    monkeypatch.setattr(size_factor_bakeoff.pd, "read_parquet", lambda _: pd.DataFrame())
    monkeypatch.setattr(size_factor_bakeoff, "prepare", lambda _: None)
    monkeypatch.setattr(size_factor_bakeoff, "simulate", lambda *_: synthetic_result())
    monkeypatch.setattr(size_factor_bakeoff, "ProcessPoolExecutor", SerialPool)
    monkeypatch.setattr(
        "sys.argv",
        [
            "size_factor_bakeoff",
            str(tmp_path / "warehouse.duckdb"),
            "--cache",
            str(cache),
            "--variants",
            "shipped",
            "--boot",
            "10",
            "--out",
            str(out),
        ],
    )
    size_factor_bakeoff.main()
    return json.loads(out.read_text(encoding="utf-8"))


def test_main_out_writes_json_of_the_real_table_and_halves(monkeypatch, tmp_path, capsys):
    loaded = run_main(monkeypatch, tmp_path)

    assert set(loaded) == {"shipped"}
    result = loaded["shipped"]
    assert set(result) == TOP_LEVEL
    assert result["rows"] == len(ANALYSES) * len(STRATA) * DAYS * PER_DAY
    assert set(result["all"]) == {"coverage", "error", "sum_ratio"}
    assert set(result["per_age_seen"]) == {f"{h}d|age{a}" for h in (7, 30) for a in range(3)}
    assert set(result["halves"]) == {"age0", "strata", "ages", "late_spread"}
    assert set(result["halves"]["age0"]) == {
        f"{h}|{late}" for h in (7, 30) for late in (False, True)
    }
    assert f"{ANALYSES[0]}|age=0d|True" in result["halves"]["strata"]
    assert "7|2|True" in result["halves"]["ages"]
    assert "7|1" in result["halves"]["late_spread"]
    assert "## dataset" in capsys.readouterr().out


def test_numpy_scalars_in_keys_are_written_as_plain_numbers():
    key = (np.int64(7), np.int64(2), np.bool_(True))
    assert size_factor_bakeoff.json_key(key) == "7|2|True"
    assert size_factor_bakeoff.json_key((np.int64(30), np.bool_(False))) == "30|False"
    loaded = json.loads(size_factor_bakeoff.results_json({"a": {key: (np.int64(1), 0.5)}}))
    assert loaded == {"a": {"7|2|True": [1, 0.5]}}
