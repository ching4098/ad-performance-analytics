"""Importing this package registers every built-in source."""

from adperf.sources import (
    conjura_mmm,
    criteo_attribution,
    criteo_uplift,
    ga4_sample,
    ga360_sample,
    hf_reczoo,
    kuairec,
    lambda_memorability,
    meta_ad_library,
    open_bandit,
    sklift_uplift,
    teads_watchtime,
    upload_csv,
)
from adperf.sources.base import REGISTRY, Capability, Route, Source, get_source

__all__ = [
    "REGISTRY",
    "Capability",
    "Route",
    "Source",
    "conjura_mmm",
    "criteo_attribution",
    "criteo_uplift",
    "ga4_sample",
    "ga360_sample",
    "get_source",
    "hf_reczoo",
    "kuairec",
    "lambda_memorability",
    "meta_ad_library",
    "open_bandit",
    "sklift_uplift",
    "teads_watchtime",
    "upload_csv",
]
