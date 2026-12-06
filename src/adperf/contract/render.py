from __future__ import annotations

from datetime import date

from adperf.contract.types import (
    AvailableGroup,
    BriefPayload,
    Calibrated,
    CapabilitiesPayload,
    ChangesPayload,
    ExplainPayload,
    ForecastClaim,
    HelloPayload,
    Job,
    JobsPayload,
    RunPayload,
    Say,
    Scored,
    Supported,
    TrackRecordPayload,
    TrackRecordRow,
    Unavailable,
    UnavailableGroup,
    UploadCommitted,
    UploadPreview,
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
            lines += [f"{'':<5}{r.say.text}" for r in row.availability.reasons]
    return lines


def _version(p: VersionPayload) -> list[str]:
    lines = [f"adperf {p.engine}, contract {p.contract}"]
    for a in p.analyses:
        lines.append(f"  {a.name}@{a.version}" + (f"[{a.params}]" if a.params else ""))
    return lines


def _headline_line(claim: ForecastClaim) -> str:
    number = claim.number
    if isinstance(number, Unavailable):
        raise TypeError("a forecast claim is always a number with an id")
    return f"{number.estimate_id[:8]}  {number.say.text}"


def _run(as_of: date, p: RunPayload, show: int) -> list[str]:
    lines: list[str] = []
    if p.totals:
        lines.append(f"as of {as_of}, recent days per campaign once late conversions arrive:")
        campaigns = list(
            dict.fromkeys(
                (c.subject.platform, c.subject.account_key, c.subject.key) for c in p.totals
            )
        )
        for c in p.totals:
            if (c.subject.platform, c.subject.account_key, c.subject.key) in campaigns[:show]:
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
    for g in p.groups:
        if isinstance(g, UnavailableGroup):
            lines.append(f"  {g.title}: not available yet")
            lines += [f"    {r.say.text}" for r in g.reasons]
        elif g.what == "forecasts":
            lines.append(f"  {g.title}: {g.count} forecast(s)")
            for claim in g.claims:
                if isinstance(claim, ForecastClaim):
                    lines.append(f"    {_headline_line(claim)}")
            if g.count > len(g.claims):
                lines.append(f"    ... {g.count - len(g.claims)} more")
    lines += [f"  {r.recommendation_id}  {r.say.text}  [{r.verdict}]" for r in p.recommendations]
    return lines


def _brief(as_of: date, p: BriefPayload) -> list[str]:
    lines = [f"Brief for {as_of}"]
    for i, pick in enumerate(p.items, 1):
        lines.append(f"  {i}. {pick.say.text}")
        lines.append(f"     {pick.effect.say.text} {pick.confidence.say.text}")
        lines.append(f"     id {pick.recommendation_id}")
    lines += [f"  {note.text}" for note in p.notes]
    lines += [f"  {u.say.text}" for u in p.follow_ups]
    return lines


def _changes(p: ChangesPayload, show: int) -> list[str]:
    if not p.campaigns:
        return [p.summary[0].text, *(f"  {u.say.text}" for u in p.unmet)]
    lines = [s.text if i < 2 else f"  {s.text}" for i, s in enumerate(p.summary)]
    for change in p.campaigns[:show]:
        lines.append(f"  {change.estimate_id[:8]}  {change.headline.text}")
        lines += [f"            {step.text}" for step in change.path]
    if len(p.campaigns) > show:
        lines.append(f"  ... {len(p.campaigns) - show} more campaign(s)")
    return lines


def _analysis(row: TrackRecordRow) -> str:
    a = row.analysis
    return f"{a.name}@{a.version}" + (f"[{a.params}]" if a.params else "")


def _table(head: str, rows: list[TrackRecordRow]) -> list[str]:
    w = max(8, *(len(r.stratum) for r in rows))
    names = list(rows[0].median_error.baselines)
    lines = [
        f"{'analysis':<28} {head:<{w}} {'n':>6}  in range (target)  "
        "median error: engine / uncorrected / " + " / ".join(names) + "   ranges"
    ]
    for r in rows:
        base = " / ".join(f"{v:.0%}" for v in r.median_error.baselines.values())
        lines.append(
            f"{_analysis(r):<28} {r.stratum:<{w}} {r.n:>6}  {r.in_range.corrected:>5.0%} "
            f"(raw {r.in_range.raw:.0%}, {r.in_range.target:.0%})   "
            f"{r.median_error.corrected:.0%} / {r.median_error.raw:.0%} / {base}   "
            f"{r.label.code.replace('_', ' ')}"
        )
    return lines


def _track_record(p: TrackRecordPayload) -> list[str]:
    if not isinstance(p.by_made_at, Scored):
        return [p.by_made_at.say.text]
    lines = _table("made at", p.by_made_at.rows)
    if isinstance(p.by_size, Scored):
        lines.append("")
        lines.append(
            "by size: the events each forecast expected (conversions, or clicks for click rate)"
        )
        lines += _table("size", p.by_size.rows)
    return lines


def _upload_preview(p: UploadPreview) -> list[str]:
    cut = "+".join(p.breakdown) or "total"
    lines = [
        f"upload {p.upload_id[:8]}  known {p.known_at}  breakdown: {cut}",
        p.say.text,
        "matched columns:",
    ]
    lines += [f"  {m.field:<17} <- {m.header}" for m in p.matched]
    lines += [f"  {i.severity:<8} {i.code}: {i.detail}" for i in p.quality]
    lines += [f"  {s.label}: {s.command}" for s in p.next_steps]
    return lines


def _job(job: Job) -> str:
    return f"{job.id}  {job.kind}  {job.state}  {job.say.text}"


def text_of(env: AnyEnvelope, *, show: int = 10) -> str:
    data = env.data
    if isinstance(data, TrackRecordPayload):
        return "\n".join(_track_record(data))
    if isinstance(data, BriefPayload):
        return "\n".join(_brief(env.as_of, data))
    if isinstance(data, ChangesPayload):
        return "\n".join(_changes(data, show))
    if isinstance(data, RunPayload):
        return "\n".join(_run(env.as_of, data, show))
    if isinstance(data, ExplainPayload):
        return "\n".join(_explain(data))
    if isinstance(data, CapabilitiesPayload):
        return "\n".join(_capabilities(data))
    if isinstance(data, VersionPayload):
        return "\n".join(_version(data))
    if isinstance(data, UploadPreview):
        return "\n".join(_upload_preview(data))
    if isinstance(data, UploadCommitted):
        return f"upload {data.upload_id[:8]}  {data.say.text}"
    if isinstance(data, HelloPayload):
        return f"adperf {data.engine}, contract {data.contract}, service {data.service_id}"
    if isinstance(data, Job):
        return _job(data)
    if isinstance(data, JobsPayload):
        return "\n".join(_job(j) for j in data.jobs) or "no jobs"
    if isinstance(data, Say):
        return data.text
    raise TypeError(f"no text layout for {type(data).__name__}")
