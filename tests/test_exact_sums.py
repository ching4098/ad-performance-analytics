from __future__ import annotations

import ast
import math
import random
import re
from datetime import date, timedelta
from importlib import import_module
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from adperf import engine

_ledger = import_module("adperf.engine._ledger")
exact_sum = import_module("adperf.engine._exact").exact_sum
snapshot = _ledger.snapshot
ENGINE = Path(__file__).resolve().parents[1] / "src" / "adperf" / "engine"
FLOAT_AGGREGATE = re.compile(
    r"\b(sum|avg|mean|favg|fsum|sumkahan|kahan_sum|product|stddev\w*|var_\w+|variance|"
    r"corr|covar_\w+|regr_\w+|bit_xor|histogram)\s*\(",
    re.IGNORECASE,
)
FIRST_DAY = date(2026, 1, 1)
DAYS = 20
CAMPAIGNS = 10
ADS = 30


def _raw_float_aggregates(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*.py")):
        if path.name == "_exact.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for hit in FLOAT_AGGREGATE.finditer(node.value):
                    found.append(f"{path.name}:{node.lineno}: {hit.group(0)}")
    for path in sorted(root.rglob("*.sql")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for hit in FLOAT_AGGREGATE.finditer(line):
                found.append(f"{path.name}:{number}: {hit.group(0)}")
    return found


def test_no_engine_sql_sums_floats_outside_exact_sum():
    assert _raw_float_aggregates(ENGINE) == [], (
        "an aggregate over floats depends on row order; build it with exact_sum"
    )


@pytest.mark.parametrize(
    "source",
    [
        "Q = 'SELECT sum(spend) FROM t'",
        "Q = 'SELECT SUM (spend) FROM t'",
        "Q = 'SELECT avg(spend) FROM t'",
        "Q = 'SELECT stddev_samp(spend) FROM t'",
        "def f(m):\n    return f'SELECT sum({m}) FROM t'",
    ],
)
def test_the_guard_flags_a_raw_float_aggregate(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert _raw_float_aggregates(tmp_path)


def test_the_guard_flags_a_raw_float_aggregate_in_a_sql_file(tmp_path):
    (tmp_path / "q.sql").write_text("SELECT\n  sum(spend)\nFROM t", encoding="utf-8")
    assert _raw_float_aggregates(tmp_path)


def test_the_guard_reads_nested_folders(tmp_path):
    (tmp_path / "deep").mkdir()
    (tmp_path / "deep" / "m.py").write_text("Q = 'SELECT sum(x) FROM t'", encoding="utf-8")
    assert _raw_float_aggregates(tmp_path)


@pytest.mark.parametrize(
    "source",
    [
        "Q = 'SELECT count(*), min(date), max(date), median(x) FROM t'",
        "def f():\n    return sum(x for x in range(3))",
    ],
)
def test_the_guard_passes_aggregates_that_do_not_sum_floats(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert not _raw_float_aggregates(tmp_path)


def _sum_in_duckdb(values: list[float], expr: str = "x") -> float | None:
    with duckdb.connect() as con:
        con.execute("CREATE TABLE t (x DOUBLE)")
        if values:
            con.executemany("INSERT INTO t VALUES (?)", [(v,) for v in values])
        return con.execute(f"SELECT {exact_sum(expr)} FROM t").fetchone()[0]


def test_exact_sum_gives_one_answer_in_any_order_within_an_ulp_of_the_true_sum():
    rng = random.Random(7)
    values = [rng.choice((-1, 1)) * rng.uniform(1e-5, 9.0) for _ in range(2000)]
    expected = math.fsum(values)
    answers = set()
    for _ in range(3):
        rng.shuffle(values)
        answers.add(_sum_in_duckdb(values))
    assert len(answers) == 1
    assert abs(answers.pop() - expected) <= math.ulp(expected)


def test_exact_sum_of_nothing_is_null():
    assert _sum_in_duckdb([]) is None
    assert _sum_in_duckdb([None]) is None


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_a_non_finite_value_is_an_error_not_a_number(bad):
    with pytest.raises(duckdb.Error, match="out of range"):
        _sum_in_duckdb([1.0, bad])


def test_a_value_beyond_the_scale_is_an_error_not_a_wrong_number():
    with pytest.raises(duckdb.Error, match="out of range"):
        _sum_in_duckdb([1.0, 1e30])


def test_a_group_total_beyond_the_headroom_is_an_error_not_a_wrong_number():
    with pytest.raises(duckdb.Error, match="Overflow"):
        _sum_in_duckdb([1e17] * 2000)


def _ingest_ads_with_uneven_spend(ledger) -> None:
    rows = []
    for t in range(DAYS):
        for campaign in range(CAMPAIGNS):
            for ad in range(ADS):
                for device in ("mobile", "desktop"):
                    step = (t * 7 + ad * 3 + campaign + len(device)) % 11
                    rows.append(
                        {
                            "date": FIRST_DAY + timedelta(days=t),
                            "campaign_id": f"c{campaign}",
                            "campaign_name": f"Campaign {campaign}",
                            "ad_id": f"ad{ad}",
                            "ad_name": f"Ad {ad}",
                            "device": device,
                            "clicks": 100.0 + ad,
                            "impressions": 2000.0 + 13 * ad,
                            "spend": (50.0 + ad) * (1 + 0.0137 * step) / 3 + 0.0071 * campaign,
                            "conversions": float(5 + step),
                        }
                    )
    frame = pd.DataFrame(rows)
    known = FIRST_DAY + timedelta(days=DAYS)
    ids = ["date", "campaign_id", "campaign_name", "ad_id", "ad_name"]
    measures = ["clicks", "impressions", "spend", "conversions"]
    for breakdown, keys in ((engine.TOTAL, ids), (engine.Breakdown(("device",)), [*ids, "device"])):
        engine.ingest_rows(
            ledger,
            frame.groupby(keys, as_index=False)[measures].sum(),
            platform="generic",
            breakdown=breakdown,
            known_at=known,
            source_file=f"ads_{breakdown.key or 'total'}.csv",
        )


def _reorder_delivery_rows(ledger) -> None:
    ledger.execute(
        "CREATE TEMP TABLE shuffled AS SELECT * FROM raw.upload_delivery ORDER BY random()"
    )
    ledger.execute("DELETE FROM raw.upload_delivery")
    ledger.execute("INSERT INTO raw.upload_delivery SELECT * FROM shuffled")
    ledger.execute("DROP TABLE shuffled")


def _answers(ledger) -> dict[str, pd.DataFrame]:
    snap = snapshot(ledger, FIRST_DAY + timedelta(days=DAYS))
    out = {"cut_stats": snap.cut_stats()}
    for level in ("campaign", "ad"):
        out[f"totals_{level}"] = snap.totals(level)
        out[f"restate_{level}"] = snap._read_restatements(level, 60)
        for breakdown in snap.breakdowns():
            out[f"cells_{level}_{breakdown.key}"] = snap.cells(breakdown, level)
    return out


def test_every_answer_is_the_same_whatever_order_the_rows_are_stored_in(ledger):
    _ingest_ads_with_uneven_spend(ledger)
    first = _answers(ledger)
    assert len(first["totals_ad"]) == DAYS * ADS

    _reorder_delivery_rows(ledger)
    second = _answers(ledger)

    for name, frame in first.items():
        pd.testing.assert_frame_equal(second[name], frame, check_exact=True, obj=name)
