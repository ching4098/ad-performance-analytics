from __future__ import annotations

from pathlib import Path
from typing import Any

from adperf.duck import open_duckdb
from adperf.sources.base import Capability, Route, Source, SourceError, register
from adperf.sqlsafe import quote_literal

HUB = "https://huggingface.co/datasets/zozonext/open-bandit/resolve/main"
CAMPAIGNS = ("all", "men", "women")
POLICIES = ("random", "bts")
COLUMNS_SHARED_BY_ALL_CAMPAIGNS = (
    "timestamp, item_id, position, click, propensity_score, "
    "user_feature_0, user_feature_1, user_feature_2, user_feature_3"
)


@register
class OpenBandit(Source):
    name = "open_bandit"
    licence = "CC BY 4.0 (ZOZO, Inc.)"
    capabilities = frozenset({Capability.AUDIENCE_SEGMENTATION, Capability.COMPETITIVE_CREATIVE})
    route = Route.PUBLIC_DATASET
    description = "ZOZOTOWN recommendation impressions with clicks under a random policy."

    def __init__(
        self, *, policies: str = "random", campaigns: str = ",".join(CAMPAIGNS), **kw: Any
    ) -> None:
        super().__init__(**kw)
        self.policies = [p.strip() for p in policies.split(",") if p.strip()]
        self.campaigns = [c.strip() for c in campaigns.split(",") if c.strip()]
        if set(self.policies) - set(POLICIES) or set(self.campaigns) - set(CAMPAIGNS):
            raise SourceError(f"policies are {POLICIES}, campaigns are {CAMPAIGNS}")

    def fetch(self, dest_dir: Path) -> list[Path]:
        dest_dir.mkdir(parents=True, exist_ok=True)
        out: list[Path] = []
        for policy in self.policies:
            for camp in self.campaigns:
                part = f"{policy}_{camp}"
                csv = self.client.download(
                    f"{HUB}/{policy}/{camp}/{camp}.csv", dest_dir / f"{part}.csv"
                )
                items = self.client.download(
                    f"{HUB}/{policy}/{camp}/item_context.csv", dest_dir / f"{part}_items.csv"
                )
                out.append(
                    self._convert(
                        csv,
                        dest_dir / f"open_bandit__{part}.parquet",
                        COLUMNS_SHARED_BY_ALL_CAMPAIGNS,
                    )
                )
                out.append(
                    self._convert(
                        items,
                        dest_dir / f"open_bandit_items__{part}.parquet",
                        "item_id, item_feature_0, item_feature_1, item_feature_2, item_feature_3",
                    )
                )
                csv.unlink()
                items.unlink()
        return out

    @staticmethod
    def _convert(src: Path, dest: Path, columns: str) -> Path:
        con = open_duckdb()
        try:
            con.execute("set memory_limit='2GB'; set preserve_insertion_order=false")
            con.execute(
                f"COPY (SELECT {columns} FROM read_csv({quote_literal(str(src))}, header = true)) "
                f"TO {quote_literal(str(dest))} (FORMAT parquet, COMPRESSION zstd)"
            )
        finally:
            con.close()
        return dest
