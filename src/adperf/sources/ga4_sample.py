"""Google Merchandise Store GA4 sample (BigQuery public data), exported per day to Parquet.

Needs `pip install 'adperf[gcp]'`, `gcloud auth application-default login`, and a GCP
project for billing (ADPERF_GCP_PROJECT or `-o project=...`). The sample covers
2020-11-01 to 2021-01-31; one day scans well under 1 GB, inside the BigQuery free tier.
"""

from __future__ import annotations

import importlib
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from adperf.sources.base import Capability, Route, Source, SourceError, register

TABLE = "bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*"
FIRST_DAY, LAST_DAY = date(2020, 11, 1), date(2021, 1, 31)
MAX_BYTES_BILLED = 2 * 1024**3

QUERY = f"""
SELECT
  PARSE_DATE('%Y%m%d', event_date) AS event_date,
  TIMESTAMP_MICROS(event_timestamp) AS event_ts,
  event_name,
  user_pseudo_id,
  TIMESTAMP_MICROS(user_first_touch_timestamp) AS user_first_touch_ts,
  (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS ga_session_id,
  (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location')
    AS page_location,
  device.category AS device_category,
  device.operating_system AS device_os,
  geo.country AS geo_country,
  traffic_source.source AS traffic_source,
  traffic_source.medium AS traffic_medium,
  traffic_source.name AS traffic_campaign,
  ecommerce.transaction_id AS transaction_id,
  ecommerce.purchase_revenue_in_usd AS purchase_revenue_usd,
  TO_JSON_STRING(event_params) AS event_params_json,
  TO_JSON_STRING(items) AS items_json
FROM `{TABLE}`
WHERE _TABLE_SUFFIX = @suffix
"""


def _days(start: date, end: date) -> list[date]:
    if start > end:
        raise SourceError("start must be on or before end")
    if start < FIRST_DAY or end > LAST_DAY:
        raise SourceError(f"GA4 sample covers {FIRST_DAY} to {LAST_DAY}")
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def _credentials() -> Any:
    """Application-default credentials, else a short-lived token from the gcloud login.

    `gcloud auth login` alone does not create application-default credentials, and
    making them needs a browser. The gcloud token lasts about an hour, enough for a fetch.
    """
    import shutil
    import subprocess

    auth = importlib.import_module("google.auth")
    try:
        creds, _ = auth.default()
        return creds
    except auth.exceptions.DefaultCredentialsError:
        pass
    gcloud = shutil.which("gcloud") or shutil.which("gcloud.cmd")
    if not gcloud:
        raise SourceError(
            "no Google credentials: run `gcloud auth application-default login`, "
            "or install gcloud and run `gcloud auth login`"
        )
    token = subprocess.run(
        [gcloud, "auth", "print-access-token"], capture_output=True, text=True, check=True
    ).stdout.strip()
    oauth2 = importlib.import_module("google.oauth2.credentials")
    return oauth2.Credentials(token)


@register
class Ga4Sample(Source):
    name = "ga4_sample"
    licence = "Google BigQuery public dataset (obfuscated sample)"
    capabilities = frozenset({Capability.CONVERSION_ATTRIBUTION, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "GA4 e-commerce event export: sessions, traffic sources, purchases."

    def __init__(
        self,
        *,
        start: str = "2021-01-01",
        end: str = "2021-01-07",
        project: str | None = None,
        bq_client: Any = None,
        **kw: Any,
    ) -> None:
        super().__init__(**kw)
        self.days = _days(date.fromisoformat(start), date.fromisoformat(end))
        self.project = project or self.settings.gcp_project
        self._bq = bq_client

    def _bigquery(self) -> tuple[Any, Any]:
        try:
            bigquery = importlib.import_module("google.cloud.bigquery")
        except ImportError as exc:
            raise SourceError("ga4_sample needs: pip install 'adperf[gcp]'") from exc
        if self._bq is None:
            if not self.project:
                raise SourceError("set ADPERF_GCP_PROJECT or pass -o project=<gcp-project-id>")
            self._bq = bigquery.Client(project=self.project, credentials=_credentials())
        return bigquery, self._bq

    def fetch(self, dest_dir: Path) -> list[Path]:
        bigquery, client = self._bigquery()
        dest_dir.mkdir(parents=True, exist_ok=True)
        out: list[Path] = []
        for day in self.days:
            suffix = day.strftime("%Y%m%d")
            target = dest_dir / f"ga4_events__{suffix}.parquet"
            if target.exists():
                out.append(target)
                continue
            config = bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("suffix", "STRING", suffix)],
                maximum_bytes_billed=MAX_BYTES_BILLED,
            )
            frame = client.query(QUERY, job_config=config).to_dataframe()
            frame.to_parquet(target, index=False)
            out.append(target)
        return out
