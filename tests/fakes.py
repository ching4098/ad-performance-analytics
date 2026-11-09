"""Offline stand-ins for remote services used by the source tests."""

from __future__ import annotations

import gzip
import io
import sys
import types
import zipfile
from types import SimpleNamespace
from typing import Any

import numpy as np
import pandas as pd
import pytest

from tests.conftest import FIXTURES

CRITEO_COLUMNS = [
    "timestamp",
    "uid",
    "campaign",
    "conversion",
    "conversion_timestamp",
    "conversion_id",
    "attribution",
    "click",
    "click_pos",
    "click_nb",
    "cost",
    "cpo",
    "time_since_last_click",
    *[f"cat{i}" for i in range(1, 10)],
]


def criteo_tsv() -> str:
    rows = [
        [0, 101, 5, 1, 3600, 9001, 1, 1, 0, 1, 0.0012, 0.05, 120, *range(9)],
        [60, 102, 5, 0, -1, -1, 0, 0, -1, 0, 0.0009, 0.0, -1, *range(9)],
        [90, 101, 7, 0, -1, -1, 0, 1, 0, 1, 0.0015, 0.0, 30, *range(9)],
    ]
    return "\t".join(CRITEO_COLUMNS) + "\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n"


def criteo_tsv_gz() -> bytes:
    return gzip.compress(criteo_tsv().encode())


def criteo_zip() -> bytes:
    tsv = criteo_tsv()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "criteo_attribution_dataset/criteo_attribution_dataset.tsv.gz",
            gzip.compress(tsv.encode()),
        )
    return buf.getvalue()


def parquet_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    return buf.getvalue()


def kuairec_matrix(n: int = 5, offset: int = 0) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "user_id": np.arange(n) + offset,
            "video_id": np.arange(n) * 10,
            "play_duration": [5000, 12000, 3000, 20000, 8000][:n],
            "video_duration": [10000] * n,
            "time": ["2020-07-05 00:08:23.438"] * n,
            "date": [20200705] * n,
            "timestamp": [1593878903.438] * n,
            "watch_ratio": [0.5, 1.2, 0.3, 2.0, 0.8][:n],
        }
    )


def install_fake_sklift(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Register a fake `sklift.datasets` built from the Hillstrom-shaped fixture."""
    calls: list[dict[str, Any]] = []
    hill = pd.read_csv(FIXTURES / "uplift_hillstrom.csv")
    rng = np.random.default_rng(0)
    n = 50

    def fetch_hillstrom(target_col: str = "visit", data_home: str | None = None, **_: Any):
        calls.append({"name": "hillstrom", "target_col": target_col, "data_home": data_home})
        targets = ["visit", "conversion", "spend"]
        return SimpleNamespace(
            data=hill.drop(columns=[*targets, "segment"]),
            target=hill[targets],
            treatment=hill["segment"],
            target_name=targets,
            treatment_name="segment",
        )

    def fetch_lenta(data_home: str | None = None, **_: Any):
        calls.append({"name": "lenta", "data_home": data_home})
        return SimpleNamespace(
            data=pd.DataFrame(
                {"age": rng.integers(18, 70, n), "gender": rng.choice(["Ж", "М"], n)}
            ),
            target=pd.Series(rng.integers(0, 2, n), name="response_att"),
            treatment=pd.Series(rng.choice(["test", "control"], n), name="group"),
            target_name="response_att",
            treatment_name="group",
        )

    def fetch_megafon(data_home: str | None = None, **_: Any):
        calls.append({"name": "megafon", "data_home": data_home})
        return SimpleNamespace(
            data=pd.DataFrame({"X_1": rng.normal(size=n), "X_2": rng.normal(size=n)}),
            target=pd.Series(rng.integers(0, 2, n), name="conversion"),
            treatment=pd.Series(rng.choice(["treatment", "control"], n), name="treatment_group"),
            target_name="conversion",
            treatment_name="treatment_group",
        )

    def fetch_x5(data_home: str | None = None, **_: Any):
        calls.append({"name": "x5", "data_home": data_home})
        ids = [f"c{i:03d}" for i in range(n)]
        clients = pd.DataFrame(
            {
                "client_id": ids,
                "first_issue_date": ["2017-08-05 15:44:48"] * n,
                "first_redeem_date": [None] * n,
                "age": rng.integers(18, 70, n),
                "gender": rng.choice(["F", "M", "U"], n),
            }
        )
        return SimpleNamespace(
            data=SimpleNamespace(
                train=pd.DataFrame({"client_id": ids}),
                clients=clients,
                purchases=pd.DataFrame({"client_id": ids, "purchase_sum": rng.random(n)}),
            ),
            target=pd.Series(rng.integers(0, 2, n), name="target"),
            treatment=pd.Series(rng.integers(0, 2, n), name="treatment_flg"),
        )

    mod = types.ModuleType("sklift.datasets")
    for fn in (fetch_hillstrom, fetch_lenta, fetch_megafon, fetch_x5):
        setattr(mod, fn.__name__, fn)
    monkeypatch.setitem(sys.modules, "sklift", types.ModuleType("sklift"))
    monkeypatch.setitem(sys.modules, "sklift.datasets", mod)
    return calls


class FakeBigQuery:
    """Minimal google.cloud.bigquery surface: Client.query(...).to_dataframe()."""

    class ScalarQueryParameter:
        def __init__(self, name: str, type_: str, value: str) -> None:
            self.name, self.type_, self.value = name, type_, value

    class QueryJobConfig:
        def __init__(self, query_parameters: list[Any], maximum_bytes_billed: int) -> None:
            self.query_parameters = query_parameters
            self.maximum_bytes_billed = maximum_bytes_billed

    def __init__(self) -> None:
        self.queries: list[tuple[str, Any]] = []

    def query(self, sql: str, job_config: Any) -> SimpleNamespace:
        self.queries.append((sql, job_config))
        suffix = job_config.query_parameters[0].value
        day = pd.Timestamp(suffix).date()
        frame = pd.DataFrame(
            {
                "event_date": [day, day],
                "event_ts": pd.to_datetime([f"{day} 10:00:00", f"{day} 10:05:00"]),
                "event_name": ["session_start", "purchase"],
                "user_pseudo_id": ["u1", "u1"],
                "user_first_touch_ts": pd.to_datetime([f"{day} 09:00:00"] * 2),
                "ga_session_id": [111, 111],
                "page_location": ["https://shop.example/", "https://shop.example/checkout"],
                "device_category": ["mobile", "mobile"],
                "device_os": ["iOS", "iOS"],
                "geo_country": ["Japan", "Japan"],
                "traffic_source": ["google", "google"],
                "traffic_medium": ["cpc", "cpc"],
                "traffic_campaign": ["winter", "winter"],
                "transaction_id": [None, "T1"],
                "purchase_revenue_usd": [None, 42.0],
                "event_params_json": ["[]", "[]"],
                "items_json": ["[]", "[]"],
            }
        )
        return SimpleNamespace(to_dataframe=lambda: frame)


def install_fake_bigquery(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = types.ModuleType("google.cloud.bigquery")
    mod.ScalarQueryParameter = FakeBigQuery.ScalarQueryParameter  # type: ignore[attr-defined]
    mod.QueryJobConfig = FakeBigQuery.QueryJobConfig  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", mod)
