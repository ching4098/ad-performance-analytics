"""Meta Ad Library API (`ads_archive`): ads, run dates and, for some ads, reach or spend.

Coverage, per Meta: any ad delivered to the EU or UK in the past year, and political or
issue ads anywhere. Ordinary commercial ads shown only in Japan are not in it.

Needs a token for an account that has finished Meta's Ad Library setup (identity
confirmation at facebook.com/ID). Store it with `adperf secret set meta-token`. The token
goes in an Authorization header, so it never appears in URLs, the cache or error text.

    adperf fetch meta_ad_library -o countries=DE,FR -o terms=sale -o pages=5
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from adperf.secrets import SecretError, require_secret
from adperf.sources.base import Capability, Route, Source, SourceError, register

UTC = timezone.utc  # datetime.UTC needs Python 3.11; this project supports 3.10
API = "https://graph.facebook.com/v21.0/ads_archive"
FIELDS = (
    "id,page_id,page_name,ad_creation_time,ad_delivery_start_time,ad_delivery_stop_time,"
    "ad_creative_bodies,ad_creative_link_titles,ad_creative_link_captions,"
    "ad_creative_link_descriptions,publisher_platforms,languages,eu_total_reach,"
    "target_ages,target_gender,target_locations,age_country_gender_reach_breakdown,"
    "beneficiary_payers,impressions,spend,currency,ad_snapshot_url"
)
AD_TYPES = ("ALL", "POLITICAL_AND_ISSUE_ADS")


@register
class MetaAdLibrary(Source):
    name = "meta_ad_library"
    licence = "Meta Ad Library API terms; research use, no resale"
    capabilities = frozenset({Capability.COMPETITIVE_CREATIVE, Capability.AUDIENCE_SEGMENTATION})
    route = Route.PUBLIC_API
    description = "Ads from Meta's Ad Library: EU/UK ads of any kind, political ads anywhere."

    def __init__(
        self,
        *,
        countries: str = "DE",
        terms: str = "",
        ad_type: str = "ALL",
        pages: str = "5",
        page_size: str = "100",
        **kw: Any,
    ) -> None:
        super().__init__(**kw)
        self.countries = [c.strip().upper() for c in countries.split(",") if c.strip()]
        self.terms = terms
        self.ad_type = ad_type.upper()
        if self.ad_type not in AD_TYPES:
            raise SourceError(f"ad_type must be one of {AD_TYPES}")
        self.pages = int(pages)
        self.page_size = int(page_size)

    def fetch(self, dest_dir: Path) -> list[Path]:
        try:
            token = require_secret("meta-token")
        except SecretError as exc:
            raise SourceError(str(exc)) from exc
        headers = {"Authorization": f"Bearer {token}"}
        params: dict[str, Any] | None = {
            "ad_reached_countries": json.dumps(self.countries),
            "ad_type": self.ad_type,
            "ad_active_status": "ALL",
            "fields": FIELDS,
            "limit": self.page_size,
        }
        if self.terms:
            assert params is not None
            params["search_terms"] = self.terms
        url = API
        rows: list[dict[str, Any]] = []
        fetched_at = datetime.now(UTC).isoformat()
        for _ in range(self.pages):
            resp = self.client.get(url, params=params, headers=headers, use_cache=False)
            body = json.loads(resp.content)
            for ad in body.get("data", []):
                rows.append(
                    {
                        "ad_id": ad.get("id"),
                        "page_id": ad.get("page_id"),
                        "page_name": ad.get("page_name"),
                        "delivery_start": ad.get("ad_delivery_start_time"),
                        "delivery_stop": ad.get("ad_delivery_stop_time"),
                        "eu_total_reach": ad.get("eu_total_reach"),
                        "query_countries": ",".join(self.countries),
                        "query_terms": self.terms,
                        "query_ad_type": self.ad_type,
                        "fetched_at": fetched_at,
                        "ad_json": json.dumps(ad, ensure_ascii=False),
                    }
                )
            nxt = body.get("paging", {}).get("next")
            if not nxt:
                break
            url, params = nxt, None  # `next` already carries the query, without the token
        if not rows:
            raise SourceError("the Ad Library returned no ads for this query")
        dest_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%H%M%S")
        target = dest_dir / f"meta_ads__{stamp}.parquet"
        src = dest_dir / f"_meta_ads_{stamp}.jsonl"
        src.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), "utf-8")
        con = duckdb.connect()
        try:
            con.execute(
                f"COPY (SELECT * FROM read_json('{src.as_posix()}', format='newline_delimited',"
                f" columns={{'ad_id':'VARCHAR','page_id':'VARCHAR','page_name':'VARCHAR',"
                f"'delivery_start':'VARCHAR','delivery_stop':'VARCHAR',"
                f"'eu_total_reach':'BIGINT','query_countries':'VARCHAR','query_terms':'VARCHAR',"
                f"'query_ad_type':'VARCHAR','fetched_at':'VARCHAR','ad_json':'VARCHAR'}}))"
                f" TO '{target.as_posix()}' (FORMAT parquet, COMPRESSION zstd)"
            )
        finally:
            con.close()
            src.unlink()
        return [target]
