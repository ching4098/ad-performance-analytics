from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import httpx
import pytest

from adperf.sources.base import REGISTRY, Capability, SourceError, all_sources, get_source
from adperf.sources.ga4_sample import Ga4Sample
from tests.conftest import FIXTURES
from tests.fakes import (
    FakeBigQuery,
    criteo_tsv_gz,
    criteo_zip,
    install_fake_bigquery,
    install_fake_sklift,
    kuairec_matrix,
    parquet_bytes,
)


def test_registry_lists_all_sources():
    names = [cls.name for cls in all_sources()]
    assert names == sorted(
        [
            "hf_reczoo",
            "sklift_uplift",
            "kuairec",
            "lambda_memorability",
            "criteo_attribution",
            "criteo_uplift",
            "open_bandit",
            "meta_ad_library",
            "teads_watchtime",
            "conjura_mmm",
            "ga4_sample",
            "ga360_sample",
            "upload_csv",
            "upworthy",
        ]
    )
    for cls in REGISTRY.values():
        assert cls.licence and cls.description
        assert cls.capabilities and all(isinstance(c, Capability) for c in cls.capabilities)


def test_unknown_source_and_bad_option():
    with pytest.raises(SourceError, match="unknown source"):
        get_source("nope")
    with pytest.raises(SourceError, match="bad options"):
        get_source("criteo_attribution", colour="blue")


def test_hf_reczoo_fetch_and_load(settings, make_client, warehouse):
    settings.hf_token = "hf_test"
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url, request.headers.get("Authorization")))
        assert request.url.path == "/datasets/reczoo/Avazu_x1/resolve/main/Avazu_x1.zip"
        return httpx.Response(200, content=(FIXTURES / "Avazu_x1.zip").read_bytes())

    src = get_source(
        "hf_reczoo", datasets="avazu_x1", settings=settings, client=make_client(handler)
    )
    files = src.fetch(settings.landing_dir("hf_reczoo"))
    assert [f.name for f in files] == [
        "reczoo_avazu_x1__test.parquet",
        "reczoo_avazu_x1__train.parquet",
        "reczoo_avazu_x1__valid.parquet",
    ]
    assert seen[0][1] == "Bearer hf_test"
    assert not any(p.name.startswith("_extract") for p in files[0].parent.iterdir())

    results = src.load(warehouse, src.landed_files())
    assert sum(r.rows for r in results) == 400
    splits = dict(
        warehouse.execute("SELECT _part, count(*) FROM raw.reczoo_avazu_x1 GROUP BY 1").fetchall()
    )
    assert splits == {"train": 280, "valid": 40, "test": 80}
    assert all(r.skipped for r in src.load(warehouse, src.landed_files()))


def test_hf_reczoo_rejects_unknown_dataset(settings):
    with pytest.raises(SourceError):
        get_source("hf_reczoo", datasets="criteo_x1", settings=settings)


def test_criteo_fetch_and_load(settings, make_client, warehouse):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "huggingface.co"
        assert request.url.path.endswith("/criteo_attribution_dataset.tsv.gz")
        return httpx.Response(200, content=criteo_tsv_gz())

    src = get_source("criteo_attribution", settings=settings, client=make_client(handler))
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == ["criteo_attribution.parquet"]
    src.load(warehouse, files)
    assert warehouse.execute(
        "SELECT sum(click), sum(conversion) FROM raw.criteo_attribution"
    ).fetchone() == (2, 1)


def test_criteo_zip_override(settings, make_client, warehouse):
    url = "https://example.org/criteo-research-attribution-dataset.zip"

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == url
        return httpx.Response(200, content=criteo_zip())

    src = get_source("criteo_attribution", url=url, settings=settings, client=make_client(handler))
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == ["criteo_attribution.parquet"]
    src.load(warehouse, files)
    assert warehouse.execute(
        "SELECT sum(click), sum(conversion) FROM raw.criteo_attribution"
    ).fetchone() == (2, 1)


def _hf_parquet_handler(partial: bool = False):
    big, small = kuairec_matrix(5), kuairec_matrix(3, offset=100)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "datasets-server.huggingface.co":
            assert request.url.params["dataset"] == "valeriol29/KuaiRec"
            base = "https://huggingface.co/api/datasets/valeriol29/KuaiRec/parquet"
            files = [
                {
                    "config": "big_matrix",
                    "split": "train",
                    "filename": "0000.parquet",
                    "url": f"{base}/big_matrix/train/0.parquet",
                },
                {
                    "config": "small_matrix",
                    "split": "train",
                    "filename": "0000.parquet",
                    "url": f"{base}/small_matrix/train/0.parquet",
                },
            ]
            return httpx.Response(200, json={"parquet_files": files, "partial": partial})
        if "big_matrix" in request.url.path:
            return httpx.Response(200, content=parquet_bytes(big))
        return httpx.Response(200, content=parquet_bytes(small))

    return handler


def test_kuairec_parquet_route(settings, make_client, warehouse):
    src = get_source("kuairec", settings=settings, client=make_client(_hf_parquet_handler()))
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == [
        "kuairec__big_matrix-train-0000.parquet",
        "kuairec__small_matrix-train-0000.parquet",
    ]
    src.load(warehouse, files)
    assert warehouse.execute("SELECT count(*) FROM raw.kuairec").fetchone()[0] == 8


def test_kuairec_config_filter(settings, make_client):
    src = get_source(
        "kuairec",
        configs="small_matrix",
        settings=settings,
        client=make_client(_hf_parquet_handler()),
    )
    assert len(src.fetch(settings.landing_dir(src.name))) == 1


def test_hf_tree_route_converts_csv(settings, make_client, warehouse):
    csv_body = kuairec_matrix(4).to_csv(index=False)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/tree/main"):
            entries = [
                {"type": "file", "path": "README.md"},
                {"type": "directory", "path": "data"},
                {"type": "file", "path": "data/small_matrix.csv"},
            ]
            return httpx.Response(200, content=json.dumps(entries))
        assert (
            request.url.path
            == "/datasets/behavior-in-the-wild/LAMBDA/resolve/main/data/small_matrix.csv"
        )
        return httpx.Response(200, text=csv_body)

    src = get_source(
        "lambda_memorability", route="tree", settings=settings, client=make_client(handler)
    )
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == ["lambda_memorability__data-small_matrix.parquet"]
    assert not (files[0].parent / "_original").exists()
    src.load(warehouse, files)
    assert warehouse.execute("SELECT count(*) FROM raw.lambda_memorability").fetchone()[0] == 4


def test_sklift_missing_dependency(settings, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "sklift.datasets", None)
    src = get_source("sklift_uplift", settings=settings)
    with pytest.raises(SourceError, match="scikit-uplift"):
        src.fetch(settings.landing_dir(src.name))


def test_sklift_fetch_and_load(settings, monkeypatch, warehouse):
    calls = install_fake_sklift(monkeypatch)
    src = get_source("sklift_uplift", settings=settings)
    files = src.fetch(settings.landing_dir(src.name))
    assert sorted(f.name for f in files) == [
        "uplift_hillstrom.parquet",
        "uplift_lenta.parquet",
        "uplift_x5_clients.parquet",
        "uplift_x5_train.parquet",
    ]
    assert calls[0]["target_col"] == "all"
    assert Path(calls[0]["data_home"]).parts[-2:] == ("cache", "sklift")
    src.load(warehouse, files)
    cols = {r[0] for r in warehouse.execute("DESCRIBE raw.uplift_hillstrom").fetchall()}
    assert {"row_id", "segment", "visit", "conversion", "spend", "recency"} <= cols


def test_ga4_exports_one_file_per_day(settings, monkeypatch, warehouse):
    install_fake_bigquery(monkeypatch)
    bq = FakeBigQuery()
    src = get_source(
        "ga4_sample", start="2021-01-30", end="2021-01-31", settings=settings, bq_client=bq
    )
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == [
        "ga4_events__20210130.parquet",
        "ga4_events__20210131.parquet",
    ]
    sql, cfg = bq.queries[0]
    assert "ga4_obfuscated_sample_ecommerce.events_*" in sql and "@suffix" in sql
    assert cfg.query_parameters[0].value == "20210130"
    assert cfg.maximum_bytes_billed > 0
    src.fetch(settings.landing_dir(src.name))
    assert len(bq.queries) == 2, "existing day files are not re-queried"
    src.load(warehouse, files)
    assert warehouse.execute("SELECT count(*) FROM raw.ga4_events").fetchone()[0] == 4


def test_ga4_validates_dates_and_project(settings, monkeypatch):
    with pytest.raises(SourceError, match="covers"):
        Ga4Sample(start="2022-01-01", end="2022-01-02", settings=settings)
    install_fake_bigquery(monkeypatch)
    src = Ga4Sample(settings=settings)
    with pytest.raises(SourceError, match="GCP_PROJECT"):
        src.fetch(settings.landing_dir("ga4_sample"))
    assert src.days[0] == dt.date(2021, 1, 1) and len(src.days) == 7


def test_upload_csv_is_idempotent(settings, warehouse):
    src = get_source(
        "upload_csv", file=str(FIXTURES / "meta_export.csv"), platform="meta", settings=settings
    )
    dest = settings.landing_dir(src.name)
    first = src.load(warehouse, src.fetch(dest))
    second = src.load(warehouse, src.fetch(dest))
    assert first[0].rows == 2 and second[0].skipped
    assert (dest / "originals").is_dir()
    assert warehouse.execute("SELECT DISTINCT currency FROM raw.upload_delivery").fetchall() == [
        ("JPY",)
    ]


def test_criteo_uplift_fetch_and_load(settings, make_client, warehouse):
    import gzip

    csv = "f0,f1,treatment,conversion,visit,exposure\n1.5,2.0,1,0,1,1\n0.5,1.0,0,0,0,0\n"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/criteo-research-uplift-v2.1.csv.gz")
        return httpx.Response(200, content=gzip.compress(csv.encode()))

    src = get_source("criteo_uplift", settings=settings, client=make_client(handler))
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == ["criteo_uplift.parquet"]
    src.load(warehouse, files)
    assert warehouse.execute(
        "SELECT sum(treatment), sum(visit) FROM raw.criteo_uplift"
    ).fetchone() == (
        1,
        1,
    )


def test_open_bandit_fetch_and_load(settings, make_client, warehouse):
    log = (
        ",timestamp,item_id,position,click,propensity_score,user_feature_0,user_feature_1,"
        "user_feature_2,user_feature_3,user-item_affinity_0\n"
        "0,2019-11-24 00:00:03+00:00,0,1,1,0.5,a,b,c,d,0.0\n"
        "1,2019-11-24 00:00:04+00:00,1,3,0,0.5,a,b,c,d,1.0\n"
    )
    items = ",item_id,item_feature_0,item_feature_1,item_feature_2,item_feature_3\n0,0,0.1,x,y,z\n"

    def handler(request: httpx.Request) -> httpx.Response:
        assert "/random/men/" in request.url.path
        body = items if request.url.path.endswith("item_context.csv") else log
        return httpx.Response(200, content=body.encode())

    src = get_source("open_bandit", campaigns="men", settings=settings, client=make_client(handler))
    files = src.fetch(settings.landing_dir(src.name))
    assert sorted(f.name for f in files) == [
        "open_bandit__random_men.parquet",
        "open_bandit_items__random_men.parquet",
    ]
    src.load(warehouse, files)
    assert warehouse.execute("SELECT count(*), sum(click) FROM raw.open_bandit").fetchone() == (
        2,
        1,
    )
    assert warehouse.execute("SELECT _part FROM raw.open_bandit_items").fetchone() == (
        "random_men",
    )
