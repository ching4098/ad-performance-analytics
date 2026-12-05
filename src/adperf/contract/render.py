from __future__ import annotations

from adperf.contract.types import (
    Calibrated,
    CapabilitiesPayload,
    ExplainPayload,
    Supported,
    VersionPayload,
)

from .types import AnyEnvelope


def _explain(p: ExplainPayload) -> list[str]:
    lines = [p.headline.text, *(f"  - {s.text}" for s in p.because)]
    lines += [f"  ! {s.text}" for s in p.caveats]
    if isinstance(p.track_record, Calibrated):
        lines.append(f"  Track record: {p.track_record.say.text}")
    return lines


def _capabilities(p: CapabilitiesPayload) -> list[str]:
    lines = []
    last = None
    for row in p.capabilities:
        where = row.scope.breakdown or "total"
        if (row.analysis, row.scope) != last:
            yes = "yes" if isinstance(row.availability, Supported) else "no"
            lines.append(f"{yes:<4} {row.title:<58} by {where} ({row.scope.level}s)")
            last = (row.analysis, row.scope)
        if not isinstance(row.availability, Supported):
            lines.append(f"{'':<5}{row.availability.say.text}")
    return lines


def _version(p: VersionPayload) -> list[str]:
    lines = [f"adperf {p.engine}, contract {p.contract}"]
    for a in p.analyses:
        lines.append(f"  {a.name}@{a.version}" + (f"[{a.params}]" if a.params else ""))
    return lines


def text_of(env: AnyEnvelope) -> str:
    data = env.data
    if isinstance(data, ExplainPayload):
        return "\n".join(_explain(data))
    if isinstance(data, CapabilitiesPayload):
        return "\n".join(_capabilities(data))
    if isinstance(data, VersionPayload):
        return "\n".join(_version(data))
    raise TypeError(f"no text layout for {type(data).__name__}")
