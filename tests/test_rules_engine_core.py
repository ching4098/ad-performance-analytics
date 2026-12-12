from __future__ import annotations

import ast
from pathlib import Path

import pytest

from adperf import engine
from adperf.ledger import Mode, open_ledger

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "src" / "adperf" / "engine"


def test_the_vocabulary_module_does_no_io_and_needs_no_dataframes():
    tree = ast.parse((ENGINE / "_types.py").read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    assert not imported & {"duckdb", "pandas", "numpy", "pathlib", "os", "io", "adperf"}


def test_the_same_split_has_the_same_key_whatever_the_order():
    a = engine.Breakdown(("placement", "device", "device"))
    b = engine.Breakdown(("Device", "placement"))
    assert a == b
    assert a.key == b.key == "device+placement"
    assert engine.Breakdown.parse(a.key) == a


def test_unknown_dimensions_are_refused_unless_file_local():
    with pytest.raises(ValueError, match="x_ name"):
        engine.Breakdown(("colour",))
    assert engine.Breakdown(("x_cat6",)).key == "x_cat6"
    with pytest.raises(ValueError):
        engine.Breakdown(("x_",))


def test_hour_is_a_dimension():
    assert "hour" in engine.DIMENSIONS
    assert engine.Breakdown(("hour",)).key == "hour"


def test_schema_setup_can_run_again(settings):
    ledger = open_ledger(settings, Mode.read).con
    engine.ensure_schema(ledger)
    engine.ensure_schema(ledger)
    tables = ledger.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'engine'"
    ).fetchone()
    assert tables is not None and tables[0] > 0
    ledger.close()
