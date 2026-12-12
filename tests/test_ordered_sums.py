from __future__ import annotations

import ast
import re
from datetime import date, timedelta
from importlib import import_module
from pathlib import Path

import pandas as pd
import pytest

from adperf import engine

_ledger = import_module("adperf.engine._ledger")
_ordered = import_module("adperf.engine._ordered")
ordered_sums = _ordered.ordered_sums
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


def _unordered_float_aggregates(root: Path) -> list[str]:
    found = []
    for path in sorted(root.glob("*.py")):
        if path.name == "_ordered.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for hit in FLOAT_AGGREGATE.finditer(node.value):
                    found.append(f"{path.name}:{node.lineno}: {hit.group(0)}")
    return found


def test_no_engine_sql_sums_floats_outside_the_ordered_helper():
    assert _unordered_float_aggregates(ENGINE) == [], (
        "an aggregate over floats depends on row order; build it with ordered_sums"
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
def test_the_guard_flags_an_unordered_float_aggregate(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert _unordered_float_aggregates(tmp_path)


@pytest.mark.parametrize(
    "source",
    [
        "Q = 'SELECT count(*), min(date), max(date), median(x) FROM t'",
        "def f():\n    return sum(x for x in range(3))",
    ],
)
def test_the_guard_passes_order_free_aggregates(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert not _unordered_float_aggregates(tmp_path)


def test_the_helper_orders_each_sum_by_the_whole_key():
    sums = ordered_sums({"a": "d.x", "b": "d.y"}, key=("k1", "k2"), prefix="d.")
    assert set(sums) == {"a", "b"}
    for expr in sums.values():
        assert "ORDER BY d.k1, d.k2" in expr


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


SITES = {
    "cells": (_ledger._CELLS_KEY, ("date", "platform", "account_key", "breakdown", "segment")),
    "totals": (_ledger._TOTALS_KEY, ("date", "platform", "account_key", "breakdown")),
    "restatements": (_ledger._VERSION_KEY, ("date", "platform", "account_key", "breakdown")),
    "cut_stats": (_ledger._STATS_KEY, ("breakdown",)),
    "score_memo": (_ledger._SCORE_KEY, ("platform", "account_key")),
}


@pytest.mark.parametrize("level", ["campaign", "ad"])
@pytest.mark.parametrize("site", SITES)
def test_each_sums_order_key_names_exactly_one_row_in_its_group(ledger, site, level):
    _ingest_ads_with_uneven_spend(ledger)
    key, group = SITES[site]
    entity = "campaign_key" if level == "campaign" else "ad_key"
    names = [*group, entity] if site != "cut_stats" else list(group)
    columns = ", ".join([*names, *key])
    rows, distinct = ledger.execute(
        f"SELECT count(*), count(DISTINCT ({columns})) "
        f"FROM engine.delivery_as_of(DATE '{FIRST_DAY + timedelta(days=DAYS)}')"
    ).fetchone()
    assert rows > 0
    assert rows == distinct
