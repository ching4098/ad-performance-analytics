"""adperf.engine: the public surface. The CLI is a thin shell over these functions.

    ingest_export / ingest_rows   data in, checked, appended to the ledger
    capabilities                  what the data supports, and what is missing
    run                           analyses -> corrected estimates -> logged -> recommendations
    explain                       one estimate, in plain language, from its own row
    track_record                  how past predictions did
    decide                        approve / reject a recommendation
    brief                         the day's recommendations, ranked and capped, and follow-ups
    replay                        run the engine day by day over dated snapshots

Every function takes the day it is answering for. Nothing in here reads the wall clock.
"""

from __future__ import annotations

from ._analyses import ANALYSES
from ._brief import Brief, FollowUp, Pick, brief, brief_lines, follow_ups

# The `X as X` imports keep names that were importable from here before the module split,
# though they are not in __all__.
from ._capability import Analysis as Analysis
from ._capability import Capability
from ._change_report import Change, ChangeReport, changes
from ._changes import ChangeDetection
from ._delay import DelayForecast
from ._explain import FLAG_TEMPLATES as FLAG_TEMPLATES
from ._explain import STEP_TEMPLATES as STEP_TEMPLATES
from ._explain import Explanation, explain
from ._ingest import UploadBlocked, UploadReport, ingest_export, ingest_rows
from ._ledger import ensure_schema
from ._run import DatedRows, RunReport, capabilities, decide, replay, run, track_record
from ._segments import SegmentRanking
from ._totals import CampaignTotal
from ._types import (
    DIMENSIONS,
    TOTAL,
    Breakdown,
    Estimate,
    Flag,
    IssueCode,
    Metric,
    Recommendation,
    ScorecardRow,
)
from ._types import IDENTITY as IDENTITY
from ._types import Finding as Finding
from ._types import Issue as Issue
from ._types import QualityReport as QualityReport
from ._types import Segment as Segment
from ._types import Severity as Severity
from ._types import Verdict as Verdict

__all__ = [
    "ANALYSES",
    "DIMENSIONS",
    "TOTAL",
    "Breakdown",
    "Brief",
    "CampaignTotal",
    "Capability",
    "Change",
    "ChangeDetection",
    "ChangeReport",
    "DatedRows",
    "DelayForecast",
    "Estimate",
    "Explanation",
    "Flag",
    "FollowUp",
    "IssueCode",
    "Metric",
    "Pick",
    "Recommendation",
    "RunReport",
    "ScorecardRow",
    "SegmentRanking",
    "UploadBlocked",
    "UploadReport",
    "brief",
    "brief_lines",
    "capabilities",
    "changes",
    "decide",
    "ensure_schema",
    "explain",
    "follow_ups",
    "ingest_export",
    "ingest_rows",
    "replay",
    "run",
    "track_record",
]
