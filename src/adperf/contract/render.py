from __future__ import annotations

from datetime import date

from adperf.contract.types import (
    AvailableGroup,
    Calibrated,
    CapabilitiesPayload,
    ExplainPayload,
    ForecastClaim,
    RunPayload,
    Supported,
    UnavailableGroup,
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


def _headline_line(claim: ForecastClaim) -> str:
    number = claim.number
    if not hasattr(number, "estimate_id"):
        raise TypeError("a forecast claim is always a number with an id")
    return f"{number.estimate_id[:8]}  {number.say.text}"


def _run(as_of: date, p: RunPayload, show: int) -> list[str]:
    lines: list[str] = []
    if p.totals:
        lines.append(f"as of {as_of}, recent days per campaign once late conversions arrive:")
        campaigns = list(dict.fromkeys((c.subject.platform, c.subject.key) for c in p.totals))
        for c in p.totals:
            if (c.subject.platform, c.subject.key) in campaigns[:show]:
                lines.append(f"  {_headline_line(c)}")
        if len(campaigns) > show:
            lines.append(f"  ... {len(campaigns) - show} more campaign(s)")
        lines.append("")
    available = [g for g in p.groups if isinstance(g, AvailableGroup)]
    forecasts = sum(g.count for g in available if g.what == "forecasts")
    answers = sum(g.count for g in available if g.what == "answers")
    lines.append(
        f"as of {as_of}   {forecasts} forecasts, {answers} segment "
        f"answers, {len(p.recommendations)} recommendation(s); {p.newly_logged} newly logged"
    )
    lines += [f"  {i.severity}: {i.detail}" for i in p.quality]
    waiting = None
    for g in p.groups:
        if isinstance(g, UnavailableGroup):
            if (g.analysis, g.title) != waiting:
                lines.append(f"  {g.title}: not available yet")
                waiting = (g.analysis, g.title)
            lines.append(f"    {g.say.text}")
        elif g.what == "forecasts":
            lines.append(f"  {g.title}: {g.count} forecast(s)")
            for claim in g.claims:
                if isinstance(claim, ForecastClaim):
                    lines.append(f"    {_headline_line(claim)}")
            if g.count > len(g.claims):
                lines.append(f"    ... {g.count - len(g.claims)} more")
    lines += [f"  {r.recommendation_id}  {r.say.text}  [{r.verdict}]" for r in p.recommendations]
    return lines


def text_of(env: AnyEnvelope, *, show: int = 10) -> str:
    data = env.data
    if isinstance(data, RunPayload):
        return "\n".join(_run(env.as_of, data, show))
    if isinstance(data, ExplainPayload):
        return "\n".join(_explain(data))
    if isinstance(data, CapabilitiesPayload):
        return "\n".join(_capabilities(data))
    if isinstance(data, VersionPayload):
        return "\n".join(_version(data))
    raise TypeError(f"no text layout for {type(data).__name__}")
