from __future__ import annotations

import gzip
import zipfile

import httpx
import pytest

from adperf.build import run_build
from adperf.inputs import read_export
from adperf.mapping import load_mapping, map_export
from adperf.sources._files import extract_members
from adperf.sources.base import get_source
from tests.test_conjura_mmm import CSV as CONJURA_CSV
from tests.test_conjura_mmm import _handler as conjura_handler


def test_an_earlier_alias_wins_when_two_headers_map_to_one_column(tmp_path):
    custom = tmp_path / "x.yaml"
    custom.write_text(
        "platform: x\ncolumns:\n  date: [Day]\n  clicks: [Link clicks, Clicks (all)]\n",
        encoding="utf-8",
    )
    export = b"Day,Clicks (all),Link clicks\n2024-01-01,90,7\n"
    mapping = load_mapping("generic", custom)
    df = map_export(read_export(export, "x.csv", mapping), "generic", mapping=mapping).frame
    assert df.iloc[0]["clicks"] == 7.0


def test_conjura_daily_keeps_the_territory_rollup_as_its_own_series(
    settings, make_client, warehouse
):
    src = get_source(
        "conjura_mmm", settings=settings, client=make_client(conjura_handler(CONJURA_CSV))
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    run_build(warehouse)
    rows, keys = warehouse.execute(
        "SELECT count(*), count(DISTINCT (series_id, date)) FROM staging.stg_conjura_mmm_daily"
    ).fetchone()
    territories_per_series = warehouse.execute(
        "SELECT max(n) FROM (SELECT count(DISTINCT territory) AS n "
        "FROM staging.stg_conjura_mmm_daily GROUP BY series_id)"
    ).fetchone()[0]
    assert rows == keys
    assert territories_per_series == 1


def test_criteo_uplift_exposure_is_neither_a_feature_nor_an_outcome(
    settings, make_client, warehouse
):
    csv = "f0,f1,treatment,conversion,visit,exposure\n1.5,2.0,1,0,1,1\n0.5,1.0,0,0,0,0\n"
    body = gzip.compress(csv.encode())
    src = get_source(
        "criteo_uplift",
        settings=settings,
        client=make_client(lambda r: httpx.Response(200, content=body)),
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    for f in range(2, 12):
        warehouse.execute(f"ALTER TABLE raw.criteo_uplift ADD COLUMN f{f} DOUBLE")
    run_build(warehouse)
    columns = {
        r[0]
        for r in warehouse.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'staging' AND table_name = 'stg_uplift_criteo'"
        ).fetchall()
    }
    assert columns and "exposure" not in columns
    outcomes = warehouse.execute(
        "SELECT DISTINCT outcome_name FROM marts.fct_uplift WHERE dataset = 'criteo' ORDER BY 1"
    ).fetchall()
    assert outcomes == [("conversion",), ("visit",)]


def test_ctr_sample_is_drawn_from_the_chosen_dataset_only(warehouse):
    pytest.importorskip("sklearn")
    from adperf.analysis.ctr_baseline import run_on_warehouse

    warehouse.execute(
        "CREATE OR REPLACE TABLE marts.fct_ctr_events AS "
        "SELECT CASE WHEN i < 200 THEN 'small' ELSE 'big' END AS dataset, "
        "CASE WHEN i % 5 = 0 THEN 'test' ELSE 'train' END AS split, "
        "CAST(i % 3 = 0 AS INTEGER) AS label, MAP {'f': CAST(i % 7 AS VARCHAR)} AS features "
        "FROM range(20000) t(i)"
    )
    r = run_on_warehouse(warehouse, "small", limit=200, n_features=2**8)
    assert r.n_train + r.n_test == 200


def test_zip_members_cannot_escape_the_destination(tmp_path):
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../../evil.csv", "x\n")
        zf.writestr("nested/dir/ok.csv", "y\n")
    dest = tmp_path / "out" / "deep"
    extracted = extract_members(archive, dest, (".csv",))
    assert extracted == [dest / "evil.csv", dest / "ok.csv"]
    assert not (tmp_path / "evil.csv").exists()
    assert sorted(p.name for p in dest.iterdir()) == ["evil.csv", "ok.csv"]
