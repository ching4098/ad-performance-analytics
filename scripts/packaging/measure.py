from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AS_OF = "2026-01-31"
START_SECONDS = 60.0
HELLO_PATH = "/hello"


def scratch_env(root: Path, ledger: Path) -> dict[str, str]:
    env = dict(os.environ)
    for key in [k for k in env if k.startswith("ADPERF_")]:
        del env[key]
    env["ADPERF_DATA_DIR"] = str(root / "data")
    env["ADPERF_LEDGER_PATH"] = str(ledger)
    env["ADPERF_SERVICE_DIR"] = str(root / "svc")
    return env


def answer_sha(stdout: bytes) -> str | None:
    try:
        body = json.loads(stdout.strip().rsplit(bytes([13]), 1)[-1])
        body["data"].pop("newly_logged", None)
    except (ValueError, KeyError, AttributeError, TypeError):
        return None
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]


def run_once(engine: list[str], args: list[str], env: dict[str, str], timeout: float = 600) -> dict:
    started = time.perf_counter()
    done = subprocess.run(
        [*engine, *args], env=env, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL
    )
    seconds = time.perf_counter() - started
    return {
        "answer_sha": answer_sha(done.stdout),
        "args": args,
        "code": done.returncode,
        "seconds": round(seconds, 3),
        "stdout_bytes": len(done.stdout),
        "stdout_sha": hashlib.sha256(done.stdout).hexdigest()[:12],
        "stderr_tail": done.stderr.decode(errors="replace")[-300:],
    }


def hello(port: int, token: str) -> int:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", HELLO_PATH, headers={"Authorization": f"Bearer {token}"})
        return conn.getresponse().status
    finally:
        conn.close()


def serve_to_hello(
    engine: list[str], env: dict[str, str], svc: Path
) -> tuple[float, subprocess.Popen]:
    info_file = svc / "service.json"
    if info_file.exists():
        info_file.unlink()
    started = time.perf_counter()
    proc = subprocess.Popen(
        [*engine, "serve"],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = started + START_SECONDS
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"serve exited early with {proc.returncode}")
        if info_file.exists():
            try:
                info = json.loads(info_file.read_text(encoding="utf-8"))
                if hello(info["port"], info["token"]) == 200:
                    return time.perf_counter() - started, proc
            except (OSError, ValueError, ConnectionError):
                pass
        time.sleep(0.005)
    proc.kill()
    raise RuntimeError("no hello within the start budget")


def stop(engine: list[str], env: dict[str, str], proc: subprocess.Popen) -> dict:
    result = run_once(engine, ["service", "stop"], env, timeout=60)
    try:
        proc.wait(timeout=30)
        exited = True
    except subprocess.TimeoutExpired:
        proc.kill()
        exited = False
    return {"stop_code": result["code"], "parent_exited": exited}


def failures(report: dict, hello_budget: float | None) -> list[str]:
    found = []
    for name, value in report.items():
        if isinstance(value, dict) and "code" in value and value["code"] != 0:
            found.append(f"{name} exited with {value['code']}")
    for index, outcome in enumerate([*report.get("stop", []), report.get("served_stop")]):
        if outcome is None:
            continue
        if outcome["stop_code"] != 0:
            found.append(f"service stop {index} exited with {outcome['stop_code']}")
        if not outcome["parent_exited"]:
            found.append(f"serve process {index} did not exit after service stop")
    if hello_budget is not None and report["hello_median"] > hello_budget:
        found.append(f"hello median {report['hello_median']} s over budget {hello_budget} s")
    return found


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Time serve to /hello and the main commands for one engine build. "
        "Exits 1 when a command or service stop fails, or the /hello median is over --hello-budget."
    )
    parser.add_argument("--engine", required=True, help="program and leading arguments, split on |")
    parser.add_argument("--label", required=True)
    parser.add_argument("--replay", required=True, type=Path)
    parser.add_argument("--upload", required=True, type=Path)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument(
        "--hello-budget", type=float, help="seconds; fail when the /hello median is over it"
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument("--skip-commands", action="store_true")
    args = parser.parse_args()
    engine = args.engine.split("|")
    report: dict = {"label": args.label, "engine": engine}
    with tempfile.TemporaryDirectory(prefix="adperf-pkg-") as tmp:
        root = Path(tmp)
        (root / "svc").mkdir()
        ledger = root / "ledger.duckdb"
        shutil.copyfile(args.replay, ledger)
        env = scratch_env(root, ledger)
        first = None
        times = []
        stops = []
        for _ in range(args.runs):
            seconds, proc = serve_to_hello(engine, env, root / "svc")
            if first is None:
                first = seconds
            times.append(seconds)
            stops.append(stop(engine, env, proc))
        report["hello_first_seconds"] = round(first, 3)
        report["hello_seconds"] = [round(t, 3) for t in times]
        report["hello_median"] = round(statistics.median(times), 3)
        report["stop"] = stops
        if not args.skip_commands:
            report["version"] = run_once(engine, ["version", "--json"], env)
            report["run_json"] = run_once(engine, ["run", "--json", "--as-of", AS_OF], env)
            report["run_json_again"] = run_once(engine, ["run", "--json", "--as-of", AS_OF], env)
            report["brief"] = run_once(engine, ["brief", "--as-of", AS_OF], env)
            fresh = root / "fresh"
            fresh.mkdir()
            upload_env = scratch_env(fresh, fresh / "ledger.duckdb")
            (fresh / "svc").mkdir()
            report["upload"] = run_once(
                engine,
                ["ingest", "upload", str(args.upload), "--yes", "--known-at", "2024-02-01"],
                upload_env,
            )
            seconds, proc = serve_to_hello(engine, env, root / "svc")
            report["served_run_json"] = run_once(engine, ["run", "--json", "--as-of", AS_OF], env)
            report["served_hello_seconds"] = round(seconds, 3)
            report["served_stop"] = stop(engine, env, proc)
    report["runs"] = args.runs
    report["failures"] = failures(report, args.hello_budget)
    text = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text, file=sys.stdout)
    if report["failures"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
