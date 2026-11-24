"""What change detection's answers say: the sentences, the total over campaigns, and the
public `changes`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, Literal

import numpy as np

from . import _ledger
from ._capability import Z80
from ._changes import LEVEL, Call, ChangeDetection, _date, _shrunk
from ._ledger import ensure_schema
from ._run import run
from ._types import Entity, Estimate, Finding

if TYPE_CHECKING:
    import duckdb


def summarise(findings: list[Finding]) -> tuple[float, float, float, list[tuple[Entity, float]]]:
    """The total over campaigns: (before, now, still to arrive, the campaigns that moved it
    beyond noise with their part of the change, largest first)."""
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
    """The steps below a campaign's change: the day and the segments that moved it."""
    return tuple(
        STEP_TEMPLATES[s.code](s.values)
        for s in finding.evidence.steps
        if s.code in ("change.day", "change.segment")
    )


def change_pct(prev: float, cur: float) -> str:
    if prev == 0:
        return "new"
    x = cur / prev - 1
    return "no change" if abs(x) < 0.005 else f"{x:+.0%}"


def headline(finding: Finding) -> str:
    """One sentence for a change answer or its next-window forecast."""
    v = {s.code: s.values for s in finding.evidence.steps}
    t, noise, call = v["change.total"], v["change.noise"], v["change.call"]
    who = finding.subject.entity.label()
    prev, cur = float(t["prev"]), float(t["cur"])
    days = (_date(t["cur_to"]) - _date(t["cur_from"])).days + 1
    if finding.commitment:
        c = finding.commitment
        why = "if the shift holds" if call["call"] == "shift" else "if the level holds"
        return (
            f"{who}, {c.target.date_from:%d %b} to {c.target.date_to:%d %b}: about "
            f"{finding.value.point:,.0f} conversions by day {t['horizon']} {why} "
            f"(80% range {finding.value.lo:,.0f} to {finding.value.hi:,.0f})."
        )
    late = cur - float(t["seen"])
    head = (
        f"{who}, {_date(t['cur_from']):%d %b} to {_date(t['cur_to']):%d %b}: "
        f"{cur:,.0f} conversions by day {t['horizon']} against {prev:,.0f} in the {days} "
        f"days before ({change_pct(prev, cur)})"
    )
    head += f", {late:,.0f} of them still to arrive. " if late >= 0.5 else ". "
    rng = f"±{float(noise['range']):.0%}"
    if call["call"] == "shift":
        return head + f"A real shift: normal variation is {rng}."
    if call["call"] == "steady":
        return head + f"Within normal variation ({rng})."
    return head + (
        f"Too early to tell: late conversions could still decide it. Check again "
        f"on {_date(call['check_on']):%d %b}."
    )


STEP_TEMPLATES = {
    "change.total": lambda v: (
        f"Conversions by day {v['horizon']} after delivery: {float(v['cur']):,.0f} from "
        f"{_date(v['cur_from']):%d %b} to {_date(v['cur_to']):%d %b} against "
        f"{float(v['prev']):,.0f} from {_date(v['prev_from']):%d %b}; clicks went from "
        f"{float(v['clicks_prev']):,.0f} to {float(v['clicks_cur']):,.0f}."
        + (
            f" {float(v['seen']):,.0f} have arrived; the rest is the delay forecast "
            f"(80% range {float(v['lo']):,.0f} to {float(v['hi']):,.0f})."
            if float(v["cur"]) - float(v["seen"]) >= 0.5
            else ""
        )
    ),
    "change.noise": lambda v: (
        f"For a campaign of this size, {LEVEL:.0%} of changes between "
        + ("adjacent windows" if v["model"] == "week" else "windows of steady days")
        + f" fall within ±{float(v['range']):.0%}"
        + (
            f" (learned from {int(v['pairs']):,} matured window pairs)."
            if v["model"] == "week"
            else " (learned from how much days scatter within a window)."
        )
        + f" This change is {abs(float(v['z'])):.1f} times its usual spread."
    ),
    "change.call": lambda v: {
        "shift": "That is outside normal variation: a real shift.",
        "steady": "That is within normal variation.",
        "too_early": (
            f"Late conversions still to come could put it on either side; the "
            f"window matures on {_date(v['check_on']):%d %b}."
        ),
    }[str(v["call"])],
    "change.day": lambda v: (
        f"The day that moved most: {_date(v['day']):%a %d %b}, {float(v['prev']):,.0f} to "
        f"{float(v['cur']):,.0f} against the same weekday before ({float(v['part']):+,.0f} "
        f"beyond noise; the campaign moved {float(v['of']):+,.0f} in all)."
    ),
    "change.segment": lambda v: (
        f"By {v['breakdown']}, it came mostly from {v['segment']}: {float(v['prev']):,.0f} "
        f"to {float(v['cur']):,.0f} ({float(v['part']):+,.0f} beyond noise; the campaign "
        f"moved {float(v['of']):+,.0f} in all)."
    ),
    "change.next": lambda v: (
        f"Next {v['days']} days: "
        + (
            "a real shift should hold at the new level."
            if v["call"] == "shift"
            else "about this window's level."
        )
        + " This forecast is scored when they mature."
    ),
}


@dataclass(frozen=True)
class Change:
    """One campaign's change: its logged answer, the call, its sentence, and the path below
    it (the day and the segments that moved it)."""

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
    #: campaigns that moved the total beyond noise, with their part, largest first
    drivers: tuple[tuple[str, float], ...]
    #: real shifts first, then too early, then steady; each by the size of its move
    campaigns: tuple[Change, ...]
    unmet: tuple[str, ...]

    @property
    def summary(self) -> tuple[str, ...]:
        if not self.campaigns:
            return ()
        (a, b), (c, d) = self.window, self.before
        change = change_pct(self.total_before, self.total)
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
    """What moved from `since` to `as_of` against the same number of days before, per
    campaign and in total, and whether each move is a real shift. The campaign answers and
    their next-window forecasts are logged like any other, so the calls get scored."""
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
                headline(e.finding),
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
