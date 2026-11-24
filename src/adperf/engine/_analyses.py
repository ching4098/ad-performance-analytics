"""The one list of analyses `run` and `capabilities` use by default. An analysis lives
in its own module and is added here.
"""

from __future__ import annotations

from ._capability import Analysis
from ._delay import EARLY_HORIZON_DAYS, FINAL_HORIZON_DAYS, DelayForecast
from ._segments import DefaultSegmentRanking
from ._totals import CampaignTotal
from ._types import Metric

#: The one list of analyses.
ANALYSES: tuple[Analysis, ...] = (
    DefaultSegmentRanking(Metric.CTR),
    DefaultSegmentRanking(Metric.CVR),
    DelayForecast(horizon_days=EARLY_HORIZON_DAYS),
    DelayForecast(horizon_days=FINAL_HORIZON_DAYS),
    CampaignTotal(delay=DelayForecast(horizon_days=EARLY_HORIZON_DAYS)),
)
