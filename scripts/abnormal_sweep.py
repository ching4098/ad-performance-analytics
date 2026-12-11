from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import abnormal_commands  # noqa: E402
import abnormal_files  # noqa: E402
import abnormal_http  # noqa: E402
from abnormal_locations import locate  # noqa: E402
from abnormal_world import ROOT, Case, Seen, World, drop, scratch_root  # noqa: E402

CLASSES = ("OK_REFUSED", "OK_HANDLED", "CRASH", "SILENT", "INCONSISTENT", "HANG")
PROBLEMS = ("CRASH", "SILENT", "INCONSISTENT", "HANG")
DEFAULT_OUT = ROOT / "docs" / "findings" / "2026-12-abnormal-input-inventory.md"
TRACE_FRAME = re.compile(r'File "([^"]*adperf[\\/][^"]+)", line (\d+), in (\w+)')


@dataclass
class Result:
    case: Case
    outcome: str
    detail: str
    code: str
    seconds: float
    accepted: bool
    harness_error: bool = False
    note: str = ""


@dataclass
class Sweep:
    results: list[Result] = field(default_factory=list)


def classify(case: Case, seen: Seen) -> tuple[str, str]:
    if seen.verdict == "hang":
        return "HANG", seen.detail
    if seen.verdict == "crash":
        return "CRASH", seen.detail
    if seen.verdict == "silent":
        return "SILENT", seen.detail
    if seen.verdict == "refused":
        if case.expect == "handle":
            return "SILENT", "valid input refused: " + seen.detail
        return "OK_REFUSED", seen.detail
    if case.expect == "refuse":
        return "SILENT", "accepted, should have been refused: " + seen.detail
    return "OK_HANDLED", seen.detail


LOOKUP_MISS = re.compile(r"no[_ ](such|single|estimate|campaign|job)|no estimate matches")


def execute(case: Case, world: World) -> Result:
    started = time.monotonic()
    box: list[Seen] = []
    errors: list[str] = []

    def work() -> None:
        try:
            box.append(case.run(world))
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {str(exc)[:200]}")

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(case.deadline)
    elapsed = time.monotonic() - started
    if errors:
        return Result(case, "HARNESS_ERROR", errors[0], "", elapsed, False, True)
    if not box:
        return Result(
            case, "HANG", f"harness deadline of {case.deadline:.0f}s passed", "", elapsed, False
        )
    seen = box[0]
    if seen.detail.startswith("fixture"):
        return Result(case, "HARNESS_ERROR", seen.detail, "", elapsed, False, True)
    outcome, detail = classify(case, seen)
    accepted = seen.verdict in ("handled", "silent") and "no message" not in seen.detail
    missed = seen.code == "404" or seen.detail.startswith("error:")
    if seen.verdict == "refused" and missed and LOOKUP_MISS.search(seen.detail):
        accepted = True
    if seen.verdict == "silent" and seen.detail.startswith("valid input"):
        accepted = False
    return Result(case, outcome, detail, seen.code, elapsed, accepted)


def mark_inconsistent(results: list[Result]) -> None:
    by_group: dict[str, list[Result]] = defaultdict(list)
    for r in results:
        if r.case.group and r.outcome not in ("CRASH", "HANG", "HARNESS_ERROR"):
            by_group[r.case.group].append(r)
    for members in by_group.values():
        flags = {r.accepted for r in members}
        client_flags = {r.case.client == "handle" for r in members if r.case.client}
        if len(flags | client_flags) < 2:
            continue
        votes = [f"{r.case.surface}:{'accepts' if r.accepted else 'refuses'}" for r in members]
        votes += [
            f"Rust client:{'accepts' if r.case.client == 'handle' else 'refuses'}"
            for r in members
            if r.case.client
        ][:1]
        surfaces = ", ".join(votes)
        for r in members:
            r.outcome = "INCONSISTENT"
            r.note = f"same input, different answers ({surfaces})"
    for r in results:
        client = r.case.client
        live = r.outcome not in ("CRASH", "HANG", "HARNESS_ERROR", "INCONSISTENT")
        if client and live and (client == "handle") != r.accepted:
            r.outcome = "INCONSISTENT"
            verdict = "accepts" if client == "handle" else "refuses"
            served = "accepts" if r.accepted else "refuses"
            r.note = f"Rust client {verdict}, {r.case.surface} {served}"


def service_tracebacks(world: World) -> Counter[str]:
    found: Counter[str] = Counter()
    services = [world.svc, *world.live]
    for svc in services:
        if not svc.err_file.exists():
            continue
        text = svc.err_file.read_text(encoding="utf-8", errors="replace")
        for block in text.split("Traceback (most recent call last):")[1:]:
            frames = TRACE_FRAME.findall(block)
            lines = [ln for ln in block.splitlines() if ln and not ln.startswith(" ")]
            last = lines[0][:120] if lines else ""
            if frames:
                file, line, func = frames[-1]
                found[
                    f"{file.replace(chr(92), '/').split('adperf/')[-1]}:{line} in {func}: {last}"
                ] += 1
    return found


COVERS_EXTRA = {
    "config.env": ("init",),
    "config.dotenv": ("init",),
    "ledger.file": ("brief", "serve"),
    "state.file": ("service status", "service stop", "brief"),
    "usage": (),
}


def declared_routes() -> set[str]:
    from adperf.service.routes import ROUTES

    return {f"{method} /{path.replace('/*', '/{id}')}" for method, path in ROUTES}


def declared_commands() -> set[str]:
    import typer.main

    from adperf.commands import app

    found: set[str] = set()

    def walk(command: object, prefix: str) -> None:
        children = getattr(command, "commands", None)
        if children:
            for name, child in children.items():
                walk(child, f"{prefix} {name}".strip())
        elif prefix:
            found.add(prefix)

    walk(typer.main.get_command(app), "")
    return found


def coverage(cases: list[Case]) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    routes: Counter[str] = Counter({r: 0 for r in declared_routes()})
    commands: Counter[str] = Counter({c: 0 for c in declared_commands()})
    for case in cases:
        entry = case.entry.replace("/*", "/{id}")
        if entry in routes:
            routes[entry] += 1
        name = entry.removeprefix("command ")
        if name in commands:
            commands[name] += 1
        for extra in COVERS_EXTRA.get(case.family, ()):
            if extra in commands:
                commands[extra] += 1
        if case.family == "usage":
            words = " ".join(case.input.split()[:3])
            for c in commands:
                if words.startswith(c):
                    commands[c] += 1
    return sorted(routes.items()), sorted(commands.items())


def cell(text: str, limit: int = 110) -> str:
    flat = text.replace("\n", " ").replace("\r", " ").replace("|", "\\|")
    flat = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in flat)
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def write_report(
    sweep: Sweep,
    out: Path,
    args: argparse.Namespace,
    seconds: float,
    traces: Counter[str],
) -> None:
    results = sorted(sweep.results, key=lambda r: r.case.id)
    counts = Counter(r.outcome for r in results)
    lines = [
        "# Abnormal input inventory",
        "",
        f"Generated {date.today().isoformat()} by `scripts/abnormal_sweep.py` in {seconds:.0f} s. "
        "Re-run it to refresh this file; nothing here is hand-edited.",
        "",
        "Command: `.venv\\Scripts\\python.exe scripts/abnormal_sweep.py"
        + (" " + " ".join(sys.argv[1:]) if sys.argv[1:] else "")
        + "`",
        "",
        "## Method",
        "",
        "Every case runs against real code paths: a real `adperf-engine serve` on a temporary `ADPERF_DATA_DIR` for routes, "
        "`python -m adperf.commands` for commands, and `engine.prepare_upload` in process for the upload reader. "
        "Ledgers are seeded with synthetic adversarial data and discarded afterwards. The main checkout's `data/` is never opened.",
        "",
        "| Class | Meaning |",
        "|---|---|",
        "| OK_REFUSED | typed 4xx, or non-zero exit with a one-line message, or a ValueError from the reader |",
        "| OK_HANDLED | accepted and the answer is correct |",
        "| CRASH | 500, dropped connection, traceback, or an exception that is not a refusal |",
        "| SILENT | accepted but wrong or lossy, or a job that failed after a 202, or a valid input refused |",
        "| INCONSISTENT | service, commands and the Rust client (`route.rs`) disagree on the same input |",
        "| HANG | no answer within the case deadline |",
        "",
        "Rust client limits are mirrored in `abnormal_http.py` (`client_day`, `client_segment`, `client_id`, `client_note`, `client_count`) from `app/crates/adperf-client/src/route.rs` and the schema limits in `adperf.inputs.limits`; a future day is a context rule the client does not check, so the client has no vote on it. A count probe is query text to the service and the same characters as a JSON number to the client; both accept only an integer written `-?[0-9]+` in range. The client is not executed.",
        f"Hypothesis is not installed in the venv, so upload-reader fuzzing uses seeded random generation ({args.random} cases, seed {args.seed}).",
        "A real 1 GB body is simulated: the declared-length cases send only headers, and the large valid-row cases stream a generated body (service: 40 MB; reader: "
        f"{abnormal_files.os.environ.get('ABNORMAL_BIG_MB', '48')} MB, in memory only).",
        "",
        "## Counts per class",
        "",
        "| Class | Cases |",
        "|---|---|",
    ]
    for name in CLASSES:
        lines.append(f"| {name} | {counts.get(name, 0)} |")
    if counts.get("HARNESS_ERROR"):
        lines.append(
            f"| HARNESS_ERROR (fixture failed, excluded from findings) | {counts['HARNESS_ERROR']} |"
        )
    lines += [
        "| total | " + str(len(results)) + " |",
        "",
        "## Counts per entry point",
        "",
        "| Entry point | " + " | ".join(CLASSES) + " | total |",
        "|---|" + "---|" * (len(CLASSES) + 1),
    ]
    per_entry: dict[str, Counter[str]] = defaultdict(Counter)
    for r in results:
        per_entry[r.case.entry][r.outcome] += 1
    for entry in sorted(per_entry):
        row = per_entry[entry]
        lines.append(
            f"| {cell(entry)} | "
            + " | ".join(str(row.get(c, 0)) for c in CLASSES)
            + f" | {sum(row.values())} |"
        )
    lines += [
        "",
        "## Counts per surface",
        "",
        "| Surface | " + " | ".join(CLASSES) + " | total |",
        "|---|" + "---|" * (len(CLASSES) + 1),
    ]
    per_surface: dict[str, Counter[str]] = defaultdict(Counter)
    for r in results:
        per_surface[r.case.surface][r.outcome] += 1
    for surface in sorted(per_surface):
        row = per_surface[surface]
        lines.append(
            f"| {surface} | "
            + " | ".join(str(row.get(c, 0)) for c in CLASSES)
            + f" | {sum(row.values())} |"
        )
    route_cover, command_cover = coverage([r.case for r in results])
    lines += [
        "",
        "## Coverage derived from the code",
        "",
        "Routes come from `ROUTES` in `routes.py`; commands come from the typer app. A zero means no case reaches it.",
        "",
        "| Entry point | Cases |",
        "|---|---|",
    ]
    lines += [f"| `{name}` | {n} |" for name, n in route_cover + command_cover]
    missing = [name for name, n in route_cover + command_cover if n == 0]
    lines += ["", f"Uncovered: {', '.join(missing) if missing else 'none'}."]
    problems = [r for r in results if r.outcome in PROBLEMS]
    lines += [
        "",
        f"## Problem cases ({len(problems)})",
        "",
        "Where the input should have been refused, and whether one shared validator covers it.",
        "",
        "| Case | Outcome | What happened | Refuse at | Shared validator |",
        "|---|---|---|---|---|",
    ]
    order = {name: i for i, name in enumerate(PROBLEMS)}
    for r in sorted(problems, key=lambda r: (order[r.outcome], r.case.family, r.case.id)):
        where, shared = locate(r.case.id, r.case.family)
        what = r.detail + (f" [{r.note}]" if r.note else "")
        lines.append(
            f"| `{r.case.id}` | {r.outcome} | {cell(what, 160)} | {where} | {cell(shared, 120)} |"
        )
    grouped: dict[tuple[str, str, str], list[Result]] = defaultdict(list)
    for r in problems:
        shape = re.sub(r"[0-9a-f]{8,}|\d+", "N", r.detail)[:70]
        grouped[(r.outcome, r.case.family, shape)].append(r)
    lines += [
        "",
        f"## Problem groups ({len(grouped)})",
        "",
        "Cases that fail the same way at the same entry, folded together.",
        "",
        "| Outcome | Cases | Family | Example case | What happened |",
        "|---|---|---|---|---|",
    ]
    for (outcome, family, _), members in sorted(
        grouped.items(), key=lambda kv: (order[kv[0][0]], -len(kv[1]))
    ):
        first = members[0]
        lines.append(
            f"| {outcome} | {len(members)} | {family} | `{first.case.id}` | {cell(first.detail, 140)} |"
        )
    if traces:
        lines += ["", "## Service log tracebacks", "", "| Count | Bottom frame |", "|---|---|"]
        for frame, n in traces.most_common():
            lines.append(f"| {n} | {cell(frame, 200)} |")
    errors = [r for r in results if r.outcome == "HARNESS_ERROR"]
    if errors:
        lines += ["", "## Harness errors (fixtures that did not start; not findings)", ""]
        lines += [f"- `{r.case.id}`: {cell(r.detail, 200)}" for r in errors]
    lines += [
        "",
        "## Every case",
        "",
        "| Case | Entry point | Input | Outcome | Detail |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        what = r.detail + (f" [{r.note}]" if r.note else "")
        lines.append(
            f"| `{r.case.id}` | {cell(r.case.entry, 40)} | {cell(r.case.input, 70)} | {r.outcome} | {cell(what, 130)} |"
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run every abnormal input against the real entry points."
    )
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument("--only", default="", help="regex on case id")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--random", type=int, default=200)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--skip-commands", action="store_true")
    p.add_argument(
        "--ids", type=Path, default=None, help="write the case id and outcome of every case"
    )
    p.add_argument(
        "--baseline", type=Path, default=None, help="write the failing case ids and their class"
    )
    p.add_argument("--list", action="store_true")
    return p.parse_args()


def collect(args: argparse.Namespace, every_platform: bool = False) -> list[Case]:
    cases = (
        abnormal_http.all_cases()
        + abnormal_files.cases_for_files()
        + abnormal_files.random_cases(args.random, args.seed)
    )
    if not args.skip_commands:
        cases += abnormal_commands.all_cases()
    if args.only:
        pattern = re.compile(args.only)
        cases = [c for c in cases if pattern.search(c.id)]
    ids = [c.id for c in cases]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    if not every_platform:
        return [c for c in cases if not c.platforms or os.name in c.platforms]
    return cases


def run_cases(
    cases: list[Case], workers: int, quiet: bool = False
) -> tuple[list[Result], Counter[str]]:
    root = scratch_root()
    world = World(root)
    try:
        problem = world.prepare()
        if problem:
            raise RuntimeError(f"setup failed: {problem}")
        last = [c for c in cases if c.family == "liveness"]
        first = sorted((c for c in cases if c.family != "liveness"), key=lambda c: -c.deadline)
        total = len(first) + len(last)
        done = 0
        lock = threading.Lock()

        def one(case: Case) -> Result:
            nonlocal done
            result = execute(case, world)
            with lock:
                done += 1
                if not quiet:
                    print(
                        f"[{done}/{total}] {result.outcome:<13} {case.id} ({result.seconds:.1f}s)",
                        flush=True,
                    )
            return result

        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(one, first))
        results += [one(c) for c in last]
        mark_inconsistent(results)
        return results, service_tracebacks(world)
    finally:
        world.close()
        drop(root)


def baseline_of(results: list[Result]) -> dict[str, str]:
    return {
        r.case.id: r.outcome
        for r in sorted(results, key=lambda r: r.case.id)
        if r.outcome in PROBLEMS
    }


def write_baseline(results: list[Result], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(baseline_of(results), indent=1) + "\n", encoding="utf-8")


def write_ids(results: list[Result], path: Path) -> None:
    path.write_text(
        "".join(f"{r.case.id}\t{r.outcome}\n" for r in sorted(results, key=lambda r: r.case.id)),
        encoding="utf-8",
    )


def main() -> int:
    args = parse()
    cases = collect(args)
    if args.list:
        for c in cases:
            print(c.id)
        return 0
    started = time.monotonic()
    try:
        results, traces = run_cases(cases, args.workers)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    sweep = Sweep(results)
    write_report(sweep, args.out, args, time.monotonic() - started, traces)
    counts = Counter(r.outcome for r in sweep.results)
    write_ids(sweep.results, args.ids or args.out.with_suffix(".ids.txt"))
    if args.baseline:
        write_baseline(results, args.baseline)
    route_cover, command_cover = coverage([r.case for r in sweep.results])
    print("uncovered:", [n for n, c in route_cover + command_cover if c == 0])
    print("report:", args.out)
    print({name: counts.get(name, 0) for name in CLASSES})
    return 0


if __name__ == "__main__":
    sys.exit(main())
