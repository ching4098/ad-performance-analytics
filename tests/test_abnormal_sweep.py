from __future__ import annotations

import argparse
import json
import os
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from scripts import abnormal_sweep
from scripts.abnormal_world import Case

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "docs" / "design"
BASELINE = DESIGN / "abnormal-baseline.json"
OS_BASELINE = DESIGN / f"abnormal-baseline.{os.name}.json"
ALL_OS = ("nt", "posix")
OUT_DIR = os.environ.get("ADPERF_SWEEP_OUT")
WORKERS = int(os.environ.get("ADPERF_SWEEP_WORKERS", "4"))
FAST_FAMILIES = ("file.reader", "file.random")


def load_file(path: Path) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_baseline() -> dict[str, str]:
    return {**load_file(BASELINE), **load_file(OS_BASELINE)}


@pytest.fixture(scope="module")
def probes() -> list[Case]:
    return abnormal_sweep.collect(
        argparse.Namespace(only="", skip_commands=False, random=200, seed=7)
    )


@pytest.fixture(scope="module")
def every_probe() -> list[Case]:
    return abnormal_sweep.collect(
        argparse.Namespace(only="", skip_commands=False, random=200, seed=7), every_platform=True
    )


def is_fast(case: Case) -> bool:
    return case.id.startswith(FAST_FAMILIES)


def compare(
    ran: list[abnormal_sweep.Result], baseline: dict[str, str], keep: Callable[[str], bool]
) -> list[str]:
    problems: list[str] = []
    failing = {r.case.id for r in ran if r.outcome in abnormal_sweep.PROBLEMS}
    ran_ids = {r.case.id for r in ran}
    for r in ran:
        if r.outcome == "HARNESS_ERROR":
            problems.append(f"fixture failed, so the case proves nothing: {r.case.id}: {r.detail}")
    detail = {r.case.id: r for r in ran}
    for case_id in sorted(failing - baseline.keys()):
        found = detail[case_id]
        problems.append(
            f"new failure outside the baseline: {case_id} [{found.outcome}] {found.detail}"
        )
    for case_id in sorted(failing & baseline.keys()):
        found = detail[case_id]
        if found.outcome != baseline[case_id]:
            problems.append(
                f"class changed, record the new class in the baseline: {case_id} "
                f"[{baseline[case_id]} -> {found.outcome}] {found.detail}"
            )
    for case_id in sorted(k for k in baseline if keep(k) and k in ran_ids and k not in failing):
        problems.append(f"now passes, remove it from the baseline: {case_id}")
    return problems


def test_a_baseline_id_that_fails_in_another_class_is_a_problem(probes: list[Case]) -> None:
    case = probes[0]

    def ran(outcome: str) -> list[abnormal_sweep.Result]:
        return [abnormal_sweep.Result(case, outcome, "", "", 0.0, accepted=True)]

    assert compare(ran("SILENT"), {case.id: "SILENT"}, lambda k: True) == []
    changed = compare(ran("INCONSISTENT"), {case.id: "SILENT"}, lambda k: True)
    assert len(changed) == 1 and "SILENT -> INCONSISTENT" in changed[0]
    assert compare(ran("OK_REFUSED"), {case.id: "SILENT"}, lambda k: True) == [
        f"now passes, remove it from the baseline: {case.id}"
    ]


def test_baseline_is_well_formed() -> None:
    files = [BASELINE, *(DESIGN / f"abnormal-baseline.{name}.json" for name in ALL_OS)]
    for path in files:
        baseline = load_file(path)
        assert baseline == dict(sorted(baseline.items())), path.name
        assert set(baseline.values()) <= set(abnormal_sweep.PROBLEMS), path.name
    common = set(load_file(BASELINE))
    for name in ALL_OS:
        shared = common & set(load_file(DESIGN / f"abnormal-baseline.{name}.json"))
        assert not shared, f"in the common baseline and in the {name} baseline: {sorted(shared)}"


def test_baseline_ids_still_exist(every_probe: list[Case]) -> None:
    named = set(load_file(BASELINE))
    for name in ALL_OS:
        named |= set(load_file(DESIGN / f"abnormal-baseline.{name}.json"))
    gone = sorted(named - {c.id for c in every_probe})
    assert not gone, (
        f"baseline ids with no probe, a case cannot be deleted to lower a count: {gone}"
    )


def test_every_route_and_command_has_a_probe(probes: list[Case]) -> None:
    routes, commands = abnormal_sweep.coverage(probes)
    bare = [name for name, n in routes + commands if n == 0]
    assert not bare, f"entry points with no probe: {bare}"


def run(selected: list[Case]) -> list[abnormal_sweep.Result]:
    started = time.monotonic()
    results, traces = abnormal_sweep.run_cases(selected, WORKERS, quiet=True)
    if OUT_DIR:
        out = Path(OUT_DIR)
        out.mkdir(parents=True, exist_ok=True)
        abnormal_sweep.write_ids(results, out / "ids.txt")
        abnormal_sweep.write_baseline(results, out / "baseline.json")
        abnormal_sweep.write_report(
            abnormal_sweep.Sweep(results),
            out / "report.md",
            argparse.Namespace(random=200, seed=7),
            time.monotonic() - started,
            traces,
        )
    return results


def test_fast_subset_against_baseline(probes: list[Case]) -> None:
    selected = [c for c in probes if is_fast(c)]
    ids = {c.id for c in selected}
    problems = compare(run(selected), load_baseline(), lambda k: k in ids)
    assert not problems, "\n".join(problems)


@pytest.mark.sweep
def test_full_sweep_against_baseline(probes: list[Case]) -> None:
    problems = compare(run(probes), load_baseline(), lambda k: True)
    assert not problems, "\n".join(problems)
