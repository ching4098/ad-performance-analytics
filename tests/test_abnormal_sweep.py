from __future__ import annotations

import argparse
import json
import os
from collections.abc import Callable
from pathlib import Path

import pytest
from scripts import abnormal_sweep
from scripts.abnormal_world import Case

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs" / "design" / "abnormal-baseline.json"
WORKERS = int(os.environ.get("ADPERF_SWEEP_WORKERS", "4"))
FAST_FAMILIES = ("file.reader", "file.random")


def load_baseline() -> dict[str, str]:
    return json.loads(BASELINE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def probes() -> list[Case]:
    return abnormal_sweep.collect(
        argparse.Namespace(only="", skip_commands=False, random=200, seed=7)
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
    for case_id in sorted(failing - baseline.keys()):
        problems.append(f"new failure outside the baseline: {case_id}")
    for case_id in sorted(k for k in baseline if keep(k) and k in ran_ids and k not in failing):
        problems.append(f"now passes, remove it from the baseline: {case_id}")
    return problems


def test_baseline_is_well_formed() -> None:
    baseline = load_baseline()
    assert baseline == dict(sorted(baseline.items()))
    assert set(baseline.values()) <= set(abnormal_sweep.PROBLEMS)


def test_baseline_ids_still_exist(probes: list[Case]) -> None:
    gone = sorted(set(load_baseline()) - {c.id for c in probes})
    assert not gone, (
        f"baseline ids with no probe, a case cannot be deleted to lower a count: {gone}"
    )


def test_every_route_and_command_has_a_probe(probes: list[Case]) -> None:
    routes, commands = abnormal_sweep.coverage(probes)
    bare = [name for name, n in routes + commands if n == 0]
    assert not bare, f"entry points with no probe: {bare}"


def run(selected: list[Case]) -> list[abnormal_sweep.Result]:
    results, _ = abnormal_sweep.run_cases(selected, WORKERS, quiet=True)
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
