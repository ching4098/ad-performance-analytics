from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from adperf import __version__
from adperf.contract.types import (
    CONTRACT_VERSION,
    AnalysisRef,
    CapabilitiesPayload,
    CapabilityRow,
    Envelope,
    ExplainPayload,
    Range,
    ScopeRef,
    SegmentRef,
    Subject,
    Supported,
    Unavailable,
    VersionPayload,
)

from . import _capability, _ledger, _say
from ._analyses import ANALYSES
from ._ledger import ensure_schema
from ._types import AnalysisKey, Entity, Interval, Segment, Unmet

if TYPE_CHECKING:
    import duckdb


def analysis_ref(key: AnalysisKey) -> AnalysisRef:
    return AnalysisRef(name=key.name, version=key.version, params=key.params)


def subject(entity: Entity) -> Subject:
    return Subject(
        platform=entity.platform, level=entity.level, key=entity.key, name=entity.label()
    )


def segment_ref(segment: Segment) -> SegmentRef:
    return SegmentRef(breakdown=segment.breakdown.key, values=list(segment.values))


def range_of(v: Interval) -> Range:
    return Range(point=v.point, lo=v.lo, hi=v.hi, level=v.level)


def unavailable(u: Unmet) -> Unavailable:
    say, steps = _say.unmet(u)
    return Unavailable(state="unavailable", reason=u.code.value, say=say, next_steps=list(steps))


def explain_view(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Envelope[ExplainPayload]:
    ensure_schema(con)
    est = _ledger.get_estimate(con, estimate_id)
    quality = _ledger.upload_quality(con, est.finding.evidence.upload_ids)
    return Envelope[ExplainPayload](
        contract=CONTRACT_VERSION,
        command="explain",
        as_of=est.as_of,
        data=_say.explanation_of(est, quality.issues),
    )


def capabilities_view(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None
) -> Envelope[CapabilitiesPayload]:
    ensure_schema(con)
    snap = _ledger.snapshot(con, as_of)
    rows = []
    for cap in _capability.detect(_capability.profile(snap), ANALYSES):
        ref = analysis_ref(cap.analysis.key)
        scope = ScopeRef(level=cap.scope.level, breakdown=cap.scope.breakdown.key)
        states: list[Supported | Unavailable] = (
            [Supported(state="supported")] if cap.supported else [unavailable(u) for u in cap.unmet]
        )
        rows += [
            CapabilityRow(analysis=ref, title=cap.analysis.title, scope=scope, availability=a)
            for a in states
        ]
    return Envelope[CapabilitiesPayload](
        contract=CONTRACT_VERSION,
        command="capabilities",
        as_of=snap.as_of,
        data=CapabilitiesPayload(capabilities=rows),
    )


def version_view(as_of: date) -> Envelope[VersionPayload]:
    return Envelope[VersionPayload](
        contract=CONTRACT_VERSION,
        command="version",
        as_of=as_of,
        data=VersionPayload(
            contract=CONTRACT_VERSION,
            engine=__version__,
            analyses=[analysis_ref(a.key) for a in ANALYSES],
        ),
    )
