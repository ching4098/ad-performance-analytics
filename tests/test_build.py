from __future__ import annotations

import httpx
import pytest

from adperf.build import run_build
from adperf.sources.base import get_source
from tests.conftest import FIXTURES
from tests.fakes import FakeBigQuery, criteo_tsv_gz, install_fake_bigquery, install_fake_sklift


def _upload(settings, warehouse, name: str, platform: str, **kw) -> None:
    src = get_source(
        "upload_csv", file=str(FIXTURES / name), platform=platform, settings=settings, **kw
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))


def _status(results):
    return {r.name: r.status for r in results}


def test_build_skips_everything_on_empty_warehouse(warehouse):
    views_on_engine_owned_ledger = {
        "staging/stg_upload_delivery.sql",
        "marts/fct_ad_delivery_daily.sql",
    }
    ledger = views_on_engine_owned_ledger
    results = run_build(warehouse)
    assert results and all(r.status == "skipped" for r in results if r.name not in ledger)
    assert all(r.status == "ok" for r in results if r.name in ledger), (
        "the upload ledger table always exists, so its views build, empty"
    )
    assert warehouse.execute("SELECT count(*) FROM marts.fct_ad_delivery_daily").fetchone()[0] == 0


def test_delivery_mart(settings, warehouse):
    for name, platform in [
        ("meta_export.csv", "meta"),
        ("google_ads_export.csv", "google_ads"),
        ("tiktok_export.csv", "tiktok"),
    ]:
        _upload(settings, warehouse, name, platform)
    status = _status(run_build(warehouse))
    assert status["staging/stg_upload_delivery.sql"] == "ok"
    assert status["marts/fct_ad_delivery_daily.sql"] == "ok"

    rows = warehouse.execute(
        "SELECT platform, count(*), sum(impressions), sum(spend) FROM marts.fct_ad_delivery_daily "
        "GROUP BY 1 ORDER BY 1"
    ).fetchall()
    assert rows == [
        ("google_ads", 2, 21500.0, 810.5),
        ("meta", 2, 22345.0, 85678.0),
        ("tiktok", 1, 30000.0, 12000.0),
    ]
    ctr, cpm, cpa, roas = warehouse.execute(
        "SELECT ctr, cpm, cpa, roas FROM marts.fct_ad_delivery_daily "
        "WHERE platform = 'meta' AND date = DATE '2024-01-15'"
    ).fetchone()
    assert ctr == pytest.approx(321 / 12345)
    assert cpm == pytest.approx(1000 * 45678 / 12345)
    assert cpa == pytest.approx(45678 / 12)
    assert roas == pytest.approx(98000 / 45678)


def test_reupload_of_overlapping_export_keeps_latest(settings, warehouse, tmp_path):
    _upload(settings, warehouse, "meta_export.csv", "meta")
    corrected = (FIXTURES / "meta_export.csv").read_text().replace('"45,678"', '"50,000"')
    fixed = tmp_path / "meta_export_corrected.csv"
    fixed.write_text(corrected)
    src = get_source("upload_csv", file=str(fixed), platform="meta", settings=settings)
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    run_build(warehouse)
    assert warehouse.execute("SELECT count(*) FROM raw.upload_delivery").fetchone()[0] == 4
    spend = warehouse.execute(
        "SELECT spend FROM marts.fct_ad_delivery_daily WHERE date = DATE '2024-01-15'"
    ).fetchone()[0]
    assert spend == 50000.0


def test_ctr_events_mart(settings, warehouse, make_client):
    handler = lambda r: httpx.Response(200, content=(FIXTURES / "Avazu_x1.zip").read_bytes())  # noqa: E731
    src = get_source(
        "hf_reczoo", datasets="avazu_x1", settings=settings, client=make_client(handler)
    )
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    status = _status(run_build(warehouse))
    assert status["staging/stg_ctr_avazu_x1.sql"] == "ok"
    assert status["staging/stg_ctr_taobaoad_x1.sql"] == "skipped"
    assert status["marts/fct_ctr_events.sql"] == "ok"
    n, clicks, splits = warehouse.execute(
        "SELECT count(*), sum(label), count(DISTINCT split) FROM marts.fct_ctr_events"
    ).fetchone()
    assert n == 400 and 0 < clicks < 400 and splits == 3
    features = warehouse.execute("SELECT features FROM marts.fct_ctr_events LIMIT 1").fetchone()[0]
    assert sorted(features) == [f"feat_{i}" for i in range(1, 7)]


def test_uplift_mart(settings, warehouse, monkeypatch):
    install_fake_sklift(monkeypatch)
    src = get_source("sklift_uplift", settings=settings)
    src.load(warehouse, src.fetch(settings.landing_dir(src.name)))
    results = run_build(warehouse)
    assert not [r for r in results if r.status == "error"], results
    counts = dict(
        warehouse.execute(
            "SELECT dataset || '/' || outcome_name, count(*) FROM marts.fct_uplift GROUP BY 1"
        ).fetchall()
    )
    assert counts == {
        "hillstrom/visit": 600,
        "hillstrom/conversion": 600,
        "hillstrom/spend": 600,
        "lenta/response_att": 50,
        "x5/target": 50,
    }
    arms = warehouse.execute(
        "SELECT treatment_arm, max(treatment) FROM marts.fct_uplift WHERE dataset = 'hillstrom' "
        "GROUP BY 1 ORDER BY 1"
    ).fetchall()
    assert arms == [("Mens E-Mail", 1), ("No E-Mail", 0), ("Womens E-Mail", 1)]


def test_other_staging_views(settings, warehouse, make_client, monkeypatch):
    criteo = get_source(
        "criteo_attribution",
        settings=settings,
        client=make_client(lambda r: httpx.Response(200, content=criteo_tsv_gz())),
    )
    criteo.load(warehouse, criteo.fetch(settings.landing_dir(criteo.name)))
    install_fake_bigquery(monkeypatch)
    ga4 = get_source(
        "ga4_sample",
        start="2021-01-31",
        end="2021-01-31",
        settings=settings,
        bq_client=FakeBigQuery(),
    )
    ga4.load(warehouse, ga4.fetch(settings.landing_dir(ga4.name)))
    status = _status(run_build(warehouse))
    assert status["staging/stg_criteo_attribution.sql"] == "ok"
    assert status["staging/stg_ga4_events.sql"] == "ok"
    assert (
        warehouse.execute(
            "SELECT count(*) FROM staging.stg_criteo_attribution "
            "WHERE conversion_ts_offset_s IS NULL"
        ).fetchone()[0]
        == 2
    )
    assert (
        warehouse.execute(
            "SELECT sum(purchase_revenue_usd) FROM staging.stg_ga4_events"
        ).fetchone()[0]
        == 42.0
    )


LAMBDA_SCENE = (
    'STRUCT("Colors" VARCHAR, "Description" VARCHAR, "Emotions" VARCHAR, "Number" VARCHAR, '
    '"Photography Style" VARCHAR, "Tags" VARCHAR, "Text Shown" VARCHAR, "Tone" VARCHAR, '
    '"Visual Complexity" VARCHAR)'
)
LAMBDA_AD_DETAILS = (
    'STRUCT("Audio" VARCHAR, "Brand" VARCHAR, "Duration" VARCHAR, "Orientation" VARCHAR, '
    f'"Pace" VARCHAR, "Scenes" {LAMBDA_SCENE}[], "Title" VARCHAR)'
)


def test_lambda_memorability_staging_over_fixture_rows(warehouse):
    warehouse.execute(
        "CREATE TABLE raw.lambda_memorability (video_id BIGINT, recall_score DOUBLE, "
        f"youtube_id VARCHAR, ad_details {LAMBDA_AD_DETAILS}, _source_file VARCHAR, "
        "_loaded_at TIMESTAMP)"
    )
    warehouse.execute(
        "INSERT INTO raw.lambda_memorability VALUES "
        "(1437, 0.33, 'fjE8uCbWEhQ', {'Audio': '', 'Brand': 'Mondelez International', "
        "'Duration': '54 second', 'Orientation': 'landscape', 'Pace': 'low', 'Scenes': ["
        "{'Colors': 'Black,Gray', 'Description': 'shows a man on a dark background', "
        "'Emotions': 'achievement', 'Number': '1', 'Photography Style': 'minimalist', "
        "'Tags': 'dark, text', 'Text Shown': 'Bournvita', 'Tone': 'neutral', "
        "'Visual Complexity': 'Low'}, "
        "{'Colors': 'Black,Dark_Green', 'Description': 'shows an animated basketball video', "
        "'Emotions': 'compete', 'Number': '2', 'Photography Style': 'sports', "
        "'Tags': 'ball, basketball', 'Text Shown': '', 'Tone': 'neutral', "
        "'Visual Complexity': ''}], 'Title': 'India - Bournvita - Basketball TV Commercial'}, "
        "'lambda_memorability__default-train-0000.parquet', TIMESTAMP '2026-12-05 00:00:00'), "
        "(37, 0.8, '3DK8I80Yhgs', {'Audio': 'Two full meals, $5.99 each.', "
        "'Brand': 'Burger King', 'Duration': '15 second', 'Orientation': 'landscape', "
        "'Pace': 'medium', 'Scenes': [{'Colors': 'Red,Gold', "
        "'Description': 'shows a retro burger king poster', 'Emotions': 'delicious', "
        "'Number': '1', 'Photography Style': '', 'Tags': 'logo, poster', "
        "'Text Shown': 'KING', 'Tone': 'warm', 'Visual Complexity': 'Low'}], "
        "'Title': 'Burger King Full Meals :15 TV Commercial'}, "
        "'lambda_memorability__data-test-00000-of-00001.parquet', "
        "TIMESTAMP '2026-12-05 00:00:00')"
    )
    assert _status(run_build(warehouse))["staging/stg_lambda_memorability.sql"] == "ok"
    columns = warehouse.execute("DESCRIBE staging.stg_lambda_memorability").fetchall()
    types = {name: col_type for name, col_type, *_ in columns}
    assert list(types) == [
        "video_id",
        "youtube_id",
        "recall_score",
        "title",
        "brand",
        "duration_text",
        "duration_s",
        "orientation",
        "pace",
        "audio_text",
        "scene_count",
        "scenes",
        "split",
        "_source_file",
    ]
    assert types["video_id"] == "BIGINT"
    assert types["recall_score"] == "DOUBLE"
    assert types["duration_s"] == "INTEGER"
    assert types["scenes"].startswith("STRUCT(scene_number INTEGER, description VARCHAR")
    rows = warehouse.execute(
        "SELECT video_id, brand, duration_s, pace, audio_text, scene_count, split, "
        "scenes[2].scene_number, scenes[2].text_shown, scenes[2].visual_complexity "
        "FROM staging.stg_lambda_memorability ORDER BY video_id"
    ).fetchall()
    assert rows == [
        (
            37,
            "Burger King",
            15,
            "medium",
            "Two full meals, $5.99 each.",
            1,
            "test",
            None,
            None,
            None,
        ),
        (1437, "Mondelez International", 54, "low", None, 2, "train", 2, None, None),
    ]
