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
from adperf.contract.types import AnyEnvelope
from adperf.ledger import connect_ledger
from adperf.service import state

ENDPOINTS = ("hello", "home", "readiness", "track-record", "jobs")
ACCEPTED = (200, 202)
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
            raise SystemExit(f"adperf serve exited early with {server.returncode}")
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


def probe(info: state.ServiceInfo) -> None:
    for path in ENDPOINTS:
        status, raw = fetch(info, path)
        if status not in ACCEPTED:
            raise SystemExit(f"GET /{path} answered {status}: {raw[:200]!r}")
        envelope = ANY.validate_json(raw)
        if envelope.contract != info.contract:
            raise SystemExit(f"GET /{path} spoke contract {envelope.contract}")
        print(f"GET /{path} {status} command={envelope.command} contract={envelope.contract}")
    bad = http.client.HTTPConnection("127.0.0.1", info.port, timeout=10)
    bad.request("GET", "/hello", headers={"Authorization": "Bearer wrong"})
    if bad.getresponse().status != 401:
        raise SystemExit("a wrong token was not refused with 401")
    print("GET /hello with a wrong token 401")


def main() -> None:
    seed()
    server = subprocess.Popen(["adperf", "serve"], env=os.environ.copy())
    try:
        info = wait_for_info(server)
        json.loads(state.info_path(get_settings()).read_text())
        probe(info)
        stopped = subprocess.run(["adperf", "service", "stop"], check=False)
        if stopped.returncode != 0:
            raise SystemExit("adperf service stop failed")
        code = server.wait(timeout=STOP_SECONDS)
        if code != 0:
            raise SystemExit(f"adperf serve exited {code} after stop")
    finally:
        if server.poll() is None:
            server.kill()
    if Path(state.info_path(get_settings())).exists():
        raise SystemExit("service.json was left behind")
    print("serve-smoke ok: service stopped and service.json removed")


if __name__ == "__main__":
    sys.exit(main())
