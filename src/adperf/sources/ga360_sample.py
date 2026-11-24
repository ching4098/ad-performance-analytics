"""Google Merchandise Store GA360 sample (BigQuery public data), one Parquet per day.

Sessions only: no hits. The sample covers 2016-08-01 to 2017-08-01 (366 daily tables). Each
query covers a run of up to 31 missing days and is dry-run first; it is refused if the
dry run is over `MAX_BYTES_BILLED`, which is also set as the job's billing cap. The full
year took 12 queries, 112 MB scanned and 141 MB billed (24 Nov 2026). Days already landed,
in this or an earlier dated landing directory, are not queried again.

Needs `pip install 'adperf[gcp]'`, a Google login (see `ga4_sample._credentials`) and a GCP
project (ADPERF_GCP_PROJECT or `-o project=...`); the BigQuery sandbox is enough.
"""

from __future__ import annotations

import importlib
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from adperf.sources.base import Capability, Route, Source, SourceError, register
from adperf.sources.ga4_sample import _credentials

TABLE = "bigquery-public-data.google_analytics_sample.ga_sessions_*"
FIRST_DAY, LAST_DAY = date(2016, 8, 1), date(2017, 8, 1)
MAX_BYTES_BILLED = 1024**3
RUN_DAYS = 31

QUERY = f"""
SELECT
  date AS day,
  visitStartTime AS visit_start_time,
  fullVisitorId AS full_visitor_id,
  visitId AS visit_id,
  visitNumber AS visit_number,
  channelGrouping AS channel_grouping,
  trafficSource.source AS traffic_source,
  trafficSource.medium AS traffic_medium,
  trafficSource.campaign AS traffic_campaign,
  device.deviceCategory AS device_category,
  totals.visits AS visits,
  totals.transactions AS transactions,
  totals.transactionRevenue AS transaction_revenue
FROM `{TABLE}`
WHERE _TABLE_SUFFIX BETWEEN @first AND @last
ORDER BY day, full_visitor_id, visit_start_time, visit_id
"""


def _days(start: date, end: date) -> list[date]:
    if start > end:
        raise SourceError("start must be on or before end")
    if start < FIRST_DAY or end > LAST_DAY:
        raise SourceError(f"GA360 sample covers {FIRST_DAY} to {LAST_DAY}")
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def _runs(days: list[date]) -> list[list[date]]:
    """Consecutive days grouped into runs of at most RUN_DAYS."""
    runs: list[list[date]] = []
    for d in days:
        if runs and d - runs[-1][-1] == timedelta(days=1) and len(runs[-1]) < RUN_DAYS:
            runs[-1].append(d)
        else:
            runs.append([d])
    return runs


def _target(dest_dir: Path, day: date) -> Path:
    return dest_dir / f"ga360_sessions__{day:%Y%m%d}.parquet"


def _landed(dest_dir: Path, day: date) -> Path | None:
    """The day's file in this landing directory or an earlier dated one beside it."""
    name = _target(dest_dir, day).name
    return next(iter(sorted(dest_dir.parent.glob(f"*/{name}"))), None)


@register
class Ga360Sample(Source):
    name = "ga360_sample"
    licence = "Google BigQuery public dataset (obfuscated sample)"
    capabilities = frozenset({Capability.CONVERSION_ATTRIBUTION, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_DATASET
    description = "GA360 sessions for a year: channel, traffic source, device, transactions."

    def __init__(
        self,
        *,
        start: str = "2016-08-01",
        end: str = "2017-08-01",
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
            raise SourceError("ga360_sample needs: pip install 'adperf[gcp]'") from exc
        if self._bq is None:
            if not self.project:
                raise SourceError("set ADPERF_GCP_PROJECT or pass -o project=<gcp-project-id>")
            self._bq = bigquery.Client(project=self.project, credentials=_credentials())
        return bigquery, self._bq

    def fetch(self, dest_dir: Path) -> list[Path]:
        missing = [d for d in self.days if _landed(dest_dir, d) is None]
        if missing:
            bigquery, client = self._bigquery()
            dest_dir.mkdir(parents=True, exist_ok=True)
            for run in _runs(missing):
                params = [
                    bigquery.ScalarQueryParameter("first", "STRING", f"{run[0]:%Y%m%d}"),
                    bigquery.ScalarQueryParameter("last", "STRING", f"{run[-1]:%Y%m%d}"),
                ]
                dry = client.query(
                    QUERY,
                    job_config=bigquery.QueryJobConfig(
                        query_parameters=params, dry_run=True, use_query_cache=False
                    ),
                )
                if dry.total_bytes_processed > MAX_BYTES_BILLED:
                    raise SourceError(
                        f"{run[0]} to {run[-1]} would scan {dry.total_bytes_processed:,} bytes, "
                        f"over the {MAX_BYTES_BILLED:,} cap"
                    )
                config = bigquery.QueryJobConfig(
                    query_parameters=params, maximum_bytes_billed=MAX_BYTES_BILLED
                )
                frame = client.query(QUERY, job_config=config).to_dataframe()
                for day in run:
                    rows = frame[frame["day"] == f"{day:%Y%m%d}"]
                    if rows.empty:
                        raise SourceError(f"no GA360 sessions returned for {day}")
                    # Written aside and renamed, so a crash never leaves a day that looks landed.
                    part = _target(dest_dir, day).with_suffix(".part")
                    rows.reset_index(drop=True).to_parquet(part, index=False)
                    part.replace(_target(dest_dir, day))
        return [p for d in self.days if (p := _landed(dest_dir, d))]
