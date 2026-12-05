from __future__ import annotations

from adperf.contract.types import NextStep, Say

from ._types import Metric, Reason, Unmet


def _upload(label: str, *flags: str) -> NextStep:
    return NextStep(label=label, command=" ".join(["adperf ingest upload FILE", *flags]))


def unmet(u: Unmet) -> tuple[Say, tuple[NextStep, ...]]:
    v = u.values
    steps: tuple[NextStep, ...] = ()
    match u.code:
        case Reason.NO_CUT:
            key = str(v["breakdown"])
            what = f"broken down by {key}" if key else "with totals"
            text = f"No export {what} has been uploaded."
            dims = [f"--dimension {d}=Header" for d in key.split("+") if d]
            steps = (_upload(f"Upload an export {what}", *dims),)
        case Reason.MISSING_COLUMN:
            text = f"The export has no {v['columns']} column."
        case Reason.NEEDS_SEGMENT:
            text = (
                "Upload an export broken down by a segment (device, age, placement, ...); "
                "map the column with --dimension name=Header if it is not recognised."
            )
            steps = (
                _upload("Upload an export broken down by a segment", "--dimension name=Header"),
            )
        case Reason.TOO_FEW_SEGMENTS:
            text = f"Only {v['have']} segment(s) in the export; at least {v['need']} are needed."
        case Reason.TOO_FEW_EVENTS:
            text = (
                f"Only {float(v['have']):,.0f} {v['column']} so far; "
                f"at least {float(v['need']):,.0f} are needed."
            )
        case Reason.TOO_FEW_DAYS:
            text = (
                f"Needs {v['need']} days of data to compare two windows; "
                f"the uploads cover {v['have']}."
            )
        case Reason.SINGLE_UPLOAD:
            text = (
                "Every date has been uploaded once, so the engine cannot tell whether late "
                "conversions are still arriving or the numbers are already final. Upload the "
                f"same dates again {v['horizon']} or more days after delivery, holding "
                f"{float(v['min_conversions']):,.0f}+ conversions in all: if they have not "
                "changed, the engine reports the numbers as final; if they grew, it forecasts "
                "the late ones."
            )
            steps = _again(v)
        case Reason.NEEDS_RESTATED_HISTORY:
            text = (
                f"Needs the same dates uploaded again {v['horizon']} or more days after "
                f"delivery, holding {float(v['min_conversions']):,.0f}+ conversions in all; the "
                "engine learns how late conversions arrive from what changed."
            )
            steps = _again(v)
        case Reason.METRIC_SUBSTITUTED:
            chosen = Metric[str(v["chosen"]).upper()]
            has = "has" if chosen is Metric.CTR else "has no"
            text = f"Segments are ranked by {chosen.words} instead: the export {has} impressions."
    return Say(code=f"unmet.{u.code.value}", text=text), steps


def _again(v: dict[str, float | int | str]) -> tuple[NextStep, ...]:
    after = str(v["after"])
    if not after:
        return (_upload("Upload the same dates again"),)
    return (_upload(f"Upload the same dates again on or after {after}", f"--known-at {after}"),)
