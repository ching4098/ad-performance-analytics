from __future__ import annotations

import http.client
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from pydantic import TypeAdapter
from tests.synthetic import day, ingest_day

from adperf import engine
from adperf.config import get_settings
from adperf.contract.types import AnyEnvelope, Computing, Failed, StaleAnswer
from adperf.ledger import connect_ledger
from adperf.service import state

ENDPOINTS = ("hello", "home", "readiness", "track-record", "jobs")
ANSWERS = ("home", "readiness", "track-record")
ANSWER_SECONDS = 90.0
POLL_SECONDS = 0.5
UNFINISHED = (Computing, StaleAnswer, Failed)
START_SECONDS = 60.0
STOP_SECONDS = 40.0
ANY = TypeAdapter(AnyEnvelope)


def seed() -> None:
    ledger = connect_ledger(settings=get_settings())
    for d in range(9):
        ingest_day(ledger, d)
    engine.answer_run(ledger, as_of=day(8))
    engine.answer_capabilities(ledger, as_of=day(8))
    ledger.close()


def wait_for_info(server: subprocess.Popen[bytes]) -> state.ServiceInfo:
    settings = get_settings()
    deadline = time.monotonic() + START_SECONDS
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise SystemExit(f"adperf-engine serve exited early with {server.returncode}")
        info = state.read_info(settings)
        if info is not None:
            return info
        time.sleep(0.2)
    raise SystemExit("service.json did not appear")


def fetch(info: state.ServiceInfo, path: str) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=30)
    try:
        conn.request("GET", f"/{path}", headers={"Authorization": f"Bearer {info.token}"})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def settle(info: state.ServiceInfo, path: str) -> tuple[int, float]:
    started = time.monotonic()
    deadline = started + ANSWER_SECONDS
    while True:
        status, raw = fetch(info, path)
        elapsed = time.monotonic() - started
        if status == 500:
            raise SystemExit(f"GET /{path} answered 500: {raw[:200]!r}")
        if status == 200:
            envelope = ANY.validate_json(raw)
            if envelope.contract != info.contract:
                raise SystemExit(f"GET /{path} spoke contract {envelope.contract}")
            if isinstance(envelope.data, Failed):
                raise SystemExit(f"GET /{path} failed: {raw[:200]!r}")
            if not isinstance(envelope.data, UNFINISHED):
                return status, elapsed
        elif status != 202:
            raise SystemExit(f"GET /{path} answered {status}: {raw[:200]!r}")
        if time.monotonic() >= deadline:
            raise SystemExit(f"GET /{path} was still {status} after {elapsed:.1f}s")
        time.sleep(POLL_SECONDS)


def probe(info: state.ServiceInfo) -> None:
    for path in ENDPOINTS:
        if path in ANSWERS:
            status, elapsed = settle(info, path)
        else:
            started = time.monotonic()
            status, raw = fetch(info, path)
            elapsed = time.monotonic() - started
            if status != 200:
                raise SystemExit(f"GET /{path} answered {status}: {raw[:200]!r}")
            envelope = ANY.validate_json(raw)
            if envelope.contract != info.contract:
                raise SystemExit(f"GET /{path} spoke contract {envelope.contract}")
        print(f"GET /{path} {status} {elapsed:.1f}s")
    bad = http.client.HTTPConnection("127.0.0.1", info.port, timeout=10)
    bad.request("GET", "/hello", headers={"Authorization": "Bearer wrong"})
    if bad.getresponse().status != 401:
        raise SystemExit("a wrong token was not refused with 401")
    print("GET /hello with a wrong token 401")


def main() -> None:
    seed()
    server = subprocess.Popen(["adperf-engine", "serve"], env=os.environ.copy())
    try:
        info = wait_for_info(server)
        json.loads(state.info_path(get_settings()).read_text())
        probe(info)
        stopped = subprocess.run(["adperf-engine", "service", "stop"], check=False)
        if stopped.returncode != 0:
            raise SystemExit("adperf-engine service stop failed")
        code = server.wait(timeout=STOP_SECONDS)
        if code != 0:
            raise SystemExit(f"adperf-engine serve exited {code} after stop")
    finally:
        if server.poll() is None:
            server.kill()
    if Path(state.info_path(get_settings())).exists():
        raise SystemExit("service.json was left behind")
    print("serve-smoke ok: service stopped and service.json removed")


if __name__ == "__main__":
    sys.exit(main())
