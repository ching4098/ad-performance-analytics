from __future__ import annotations

import duckdb
import pandas as pd
import pytest

from adperf.loading import load_parquet
from adperf.warehouse import SCHEMAS, table_exists


def test_init_creates_schemas_and_log(warehouse):
    schemas = {
        r[0]
        for r in warehouse.execute("SELECT schema_name FROM information_schema.schemata").fetchall()
    }
    assert set(SCHEMAS) <= schemas
    assert table_exists(warehouse, "main._load_log")


def test_load_is_idempotent_by_checksum(warehouse, tmp_path):
    path = tmp_path / "events__day1.parquet"
    pd.DataFrame({"a": [1, 2, 3]}).to_parquet(path)
    first = load_parquet(
        warehouse, source="t", table="raw.events", path=path, extra={"_part": "day1"}
    )
    second = load_parquet(warehouse, source="t", table="raw.events", path=path)
    assert (first.rows, first.skipped) == (3, False)
    assert (second.rows, second.skipped) == (0, True)
    assert warehouse.execute("SELECT count(*) FROM raw.events").fetchone()[0] == 3
    log = warehouse.execute(
        "SELECT source, table_name, rows, length(checksum) FROM _load_log"
    ).fetchall()
    assert log == [("t", "raw.events", 3, 64)]
    cols = [r[0] for r in warehouse.execute("DESCRIBE raw.events").fetchall()]
    assert cols == ["a", "_part", "_source_file", "_loaded_at"]


def test_load_adds_new_columns(warehouse, tmp_path):
    p1, p2 = tmp_path / "a.parquet", tmp_path / "b.parquet"
    pd.DataFrame({"a": [1]}).to_parquet(p1)
    pd.DataFrame({"a": [2], "b": ["x"]}).to_parquet(p2)
    load_parquet(warehouse, source="t", table="raw.drift", path=p1)
    load_parquet(warehouse, source="t", table="raw.drift", path=p2)
    rows = warehouse.execute("SELECT a, b FROM raw.drift ORDER BY a").fetchall()
    assert rows == [(1, None), (2, "x")]


def test_failed_load_rolls_back(warehouse, tmp_path):
    good, bad = tmp_path / "good.parquet", tmp_path / "bad.parquet"
    pd.DataFrame({"a": [1]}).to_parquet(good)
    pd.DataFrame({"a": ["not-an-int"]}).to_parquet(bad)
    load_parquet(warehouse, source="t", table="raw.strict", path=good)
    with pytest.raises(duckdb.Error):
        load_parquet(warehouse, source="t", table="raw.strict", path=bad)
    assert warehouse.execute("SELECT count(*) FROM raw.strict").fetchone()[0] == 1
    assert warehouse.execute("SELECT count(*) FROM _load_log").fetchone()[0] == 1
