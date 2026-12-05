from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, Literal

import numpy as np

from . import _ledger, _say
from ._capability import Z80
from ._changes import Call, ChangeDetection, _shrunk
from ._ledger import ensure_schema
from ._run import run
from ._types import Entity, Estimate, Finding, Unmet

if TYPE_CHECKING:
    import duckdb


def summarise(findings: list[Finding]) -> tuple[float, float, float, list[tuple[Entity, float]]]:
    if not findings:
        return 0.0, 0.0, 0.0, []
    v = [{s.code: s.values for s in f.evidence.steps} for f in findings]
    prev = np.array([float(x["change.total"]["prev"]) for x in v])
    cur = np.array([float(x["change.total"]["cur"]) for x in v])
    seen = np.array([float(x["change.total"]["seen"]) for x in v])
    rel = np.array([float(x["change.noise"]["rel"]) for x in v])
    spread = np.array([(f.value.hi - f.value.lo) / (2 * Z80) for f in findings])
    m = (prev + cur) / 2
    sign = 1.0 if cur.sum() >= prev.sum() else -1.0
    part = _shrunk(cur - prev, prev + cur + rel * m**2 + spread**2) * sign
    order = [i for i in np.argsort(-part) if part[i] > 0]
    return (
        float(prev.sum()),
        float(cur.sum()),
        float((cur - seen).sum()),
        [(findings[i].subject.entity, float(part[i] * sign)) for i in order],
    )


def moved(finding: Finding) -> float:
    t = next(s.values for s in finding.evidence.steps if s.code == "change.total")
    return float(t["cur"]) - float(t["prev"])


def call_of(finding: Finding) -> Call:
    call = next(s.values["call"] for s in finding.evidence.steps if s.code == "change.call")
    if call not in ("shift", "steady", "too_early"):
        raise ValueError(f"unknown change call {call!r}")
    return call  # type: ignore[return-value]


def path(finding: Finding) -> tuple[str, ...]:
    return tuple(
        _say.STEP_TEMPLATES[s.code](s.values)
        for s in finding.evidence.steps
        if s.code in ("change.day", "change.segment")
    )


@dataclass(frozen=True)
class Change:
    estimate: Estimate
    call: Literal["shift", "steady", "too_early"]
    headline: str
    path: tuple[str, ...]


@dataclass(frozen=True)
class ChangeReport:
    as_of: date
    window: tuple[date, date]
    before: tuple[date, date]
    total_before: float
    total: float
    still_to_arrive: float
    drivers: tuple[tuple[str, float], ...]
    campaigns: tuple[Change, ...]
    unmet: tuple[Unmet, ...]

    @property
    def summary(self) -> tuple[str, ...]:
        if not self.campaigns:
            return ()
        (a, b), (c, d) = self.window, self.before
        change = _say.change_pct(self.total_before, self.total)
        lines = [
            f"as of {self.as_of}: {a:%d %b} to {b:%d %b} against {c:%d %b} to {d:%d %b}, "
            "conversions by day 7 after delivery",
            f"All campaigns: {self.total:,.0f} against {self.total_before:,.0f} ({change})"
            + (
                f", {self.still_to_arrive:,.0f} of them still to arrive."
                if self.still_to_arrive >= 0.5
                else "."
            ),
        ]
        if self.drivers:
            lines.append(
                "  Most of the change came from "
                + ", ".join(f"{name} ({part:+,.0f})" for name, part in self.drivers[:3])
                + "."
            )
        else:
            lines.append("  No campaign moved it beyond normal variation.")
        count = {
            k: sum(c.call == k for c in self.campaigns) for k in ("shift", "too_early", "steady")
        }
        lines.append(
            f"  {count['shift']} real shift(s), {count['too_early']} too early to "
            f"tell, {count['steady']} within normal variation."
        )
        return tuple(lines)


def changes(
    con: duckdb.DuckDBPyConnection, *, as_of: date | None = None, since: date | None = None
) -> ChangeReport:
    ensure_schema(con)
    day = _ledger.snapshot(con, as_of).as_of
    days = (day - since).days + 1 if since else 7
    if days < 1:
        raise ValueError(f"--since {since} is after the day answered, {day}")
    analysis = ChangeDetection(window_days=days)
    report = run(con, as_of=day, analyses=(analysis,))
    answers = [e for e in report.estimates if not e.is_prediction]
    rank = {"shift": 0, "too_early": 1, "steady": 2}
    items = sorted(
        (
            Change(
                e,
                call_of(e.finding),
                _say.change_headline(e.finding).text,
                path(e.finding),
            )
            for e in answers
        ),
        key=lambda c: (
            rank[c.call],
            -abs(moved(c.estimate.finding)),
            c.estimate.finding.subject.entity,
        ),
    )
    before, total, late, drivers = summarise([e.finding for e in answers])
    start = day - timedelta(days=days - 1)
    return ChangeReport(
        as_of=day,
        window=(start, day),
        before=(start - timedelta(days=days), start - timedelta(days=1)),
        total_before=before,
        total=total,
        still_to_arrive=late,
        drivers=tuple((e.label(), part) for e, part in drivers),
        campaigns=tuple(items),
        unmet=tuple(dict.fromkeys(u for c in report.capabilities for u in c.unmet)),
    )
