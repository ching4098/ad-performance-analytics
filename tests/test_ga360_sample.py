"""ga360_sample: dry run before every query, one file per day, landed days never re-queried.

The BigQuery client is a fake returning two made-up sessions per day; no analytical number
comes from it.
"""

from __future__ import annotations

import sys
import types
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest

from adperf.build import run_build
from adperf.sources.base import SourceError, get_source


class FakeBigQuery:
    class ScalarQueryParameter:
        def __init__(self, name: str, type_: str, value: str) -> None:
            self.name, self.type_, self.value = name, type_, value

    class QueryJobConfig:
        def __init__(
            self,
            query_parameters: list[Any],
            maximum_bytes_billed: int | None = None,
            dry_run: bool = False,
            use_query_cache: bool = True,
        ) -> None:
            self.query_parameters = query_parameters
            self.maximum_bytes_billed = maximum_bytes_billed
            self.dry_run = dry_run

    def __init__(self, dry_bytes: int = 300_000) -> None:
        self.dry_bytes = dry_bytes
        self.jobs: list[tuple[str, str, bool, int | None]] = []

    def query(self, sql: str, job_config: Any) -> SimpleNamespace:
        first, last = (p.value for p in job_config.query_parameters)
        self.jobs.append((first, last, job_config.dry_run, job_config.maximum_bytes_billed))
        if job_config.dry_run:
            return SimpleNamespace(total_bytes_processed=self.dry_bytes)
        days = pd.date_range(first, last)
        frame = pd.DataFrame(
            {
                "day": [f"{d:%Y%m%d}" for d in days for _ in range(2)],
                "visit_start_time": [int(d.timestamp()) + i for d in days for i in range(2)],
                "full_visitor_id": ["v1", "v2"] * len(days),
                "visit_id": [1, 2] * len(days),
                "visit_number": [1, 3] * len(days),
                "channel_grouping": ["Organic Search", "Referral"] * len(days),
                "traffic_source": ["google", "example.com"] * len(days),
                "traffic_medium": ["organic", "referral"] * len(days),
                "traffic_campaign": ["(not set)"] * 2 * len(days),
                "device_category": ["desktop", "mobile"] * len(days),
                "visits": [1, 1] * len(days),
                "transactions": [None, 1] * len(days),
                "transaction_revenue": [None, 25_500_000] * len(days),
            }
        )
        return SimpleNamespace(to_dataframe=lambda: frame)


@pytest.fixture
def bq(monkeypatch: pytest.MonkeyPatch) -> FakeBigQuery:
    mod = types.ModuleType("google.cloud.bigquery")
    mod.ScalarQueryParameter = FakeBigQuery.ScalarQueryParameter  # type: ignore[attr-defined]
    mod.QueryJobConfig = FakeBigQuery.QueryJobConfig  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", mod)
    return FakeBigQuery()


def test_lands_one_file_per_day_after_a_dry_run(settings, bq, con):
    src = get_source(
        "ga360_sample", start="2016-12-30", end="2017-01-02", settings=settings, bq_client=bq
    )
    files = src.fetch(settings.landing_dir(src.name))
    assert [f.name for f in files] == [
        f"ga360_sessions__{d}.parquet" for d in ("20161230", "20161231", "20170101", "20170102")
    ]
    assert bq.jobs == [
        ("20161230", "20170102", True, None),
        ("20161230", "20170102", False, 1024**3),
    ]
    src.load(con, files)
    run_build(con)
    rows = con.execute(
        "SELECT count(*), sum(transactions), sum(revenue_usd), min(session_date) "
        "FROM staging.stg_ga360_sessions"
    ).fetchone()
    assert rows == (8, 4, 102.0, date(2016, 12, 30))


def test_reruns_query_only_days_not_landed_anywhere(settings, bq):
    earlier = settings.landing_dir("ga360_sample", date(2026, 1, 1))
    get_source(
        "ga360_sample", start="2017-01-01", end="2017-01-02", settings=settings, bq_client=bq
    ).fetch(earlier)
    bq.jobs.clear()
    src = get_source(
        "ga360_sample", start="2016-12-31", end="2017-01-03", settings=settings, bq_client=bq
    )
    files = src.fetch(settings.landing_dir(src.name))
    assert len(files) == 4 and sum(f.parent == earlier for f in files) == 2
    assert [(a, b) for a, b, dry, _ in bq.jobs if not dry] == [
        ("20161231", "20161231"),
        ("20170103", "20170103"),
    ]
    bq.jobs.clear()
    src.fetch(settings.landing_dir(src.name))
    assert bq.jobs == []


def test_long_spans_split_into_runs_of_a_month(settings, bq):
    get_source(
        "ga360_sample", start="2016-08-01", end="2016-10-15", settings=settings, bq_client=bq
    ).fetch(settings.landing_dir("ga360_sample"))
    runs = [(a, b) for a, b, dry, _ in bq.jobs if not dry]
    assert runs == [("20160801", "20160831"), ("20160901", "20161001"), ("20161002", "20161015")]


def test_refuses_a_query_whose_dry_run_is_over_the_cap(settings, bq):
    bq.dry_bytes = 2 * 1024**3
    src = get_source(
        "ga360_sample", start="2017-01-01", end="2017-01-01", settings=settings, bq_client=bq
    )
    with pytest.raises(SourceError, match="over the"):
        src.fetch(settings.landing_dir(src.name))
    assert all(dry for *_, dry, _cap in bq.jobs)


def test_validates_dates(settings):
    with pytest.raises(SourceError, match="covers"):
        get_source("ga360_sample", start="2017-07-30", end="2017-08-02", settings=settings)
    src = get_source("ga360_sample", settings=settings)
    assert src.days[0] == date(2016, 8, 1) and src.days[-1] - src.days[0] == timedelta(days=365)
