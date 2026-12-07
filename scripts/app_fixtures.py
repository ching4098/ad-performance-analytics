from __future__ import annotations

import http.client
import json
import sys
import tempfile
import time
from pathlib import Path

from tests.synthetic import day, ingest_day

from adperf import engine
from adperf.config import Settings
from adperf.ledger import connect_ledger
from adperf.service.app import Service

CASES = {"home_ready": 9, "home_too_early": 2, "home_empty": 0}


def fetch(svc: Service, path: str) -> dict:
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=60)
        conn.request("GET", path, headers={"Authorization": f"Bearer {svc.token}"})
        response = conn.getresponse()
        body = json.loads(response.read())
        conn.close()
        if response.status == 200:
            return body
        time.sleep(0.2)
    raise TimeoutError(path)


def home_for(days: int, root: Path) -> dict:
    settings = Settings(
        data_dir=root / "data", service_dir=root / "state", contact="fixtures@example.com"
    )
    ledger = connect_ledger(settings=settings)
    for d in range(days):
        ingest_day(ledger, d)
    if days:
        engine.answer_run(ledger, as_of=day(days - 1))
    ledger.close()
    svc = Service(settings)
    svc.start()
    try:
        return fetch(svc, f"/home?as_of={day(max(days - 1, 0)).isoformat()}")
    finally:
        svc.stop()


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, days in CASES.items():
        with tempfile.TemporaryDirectory() as tmp:
            payload = home_for(days, Path(tmp))
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, len(payload["data"]["campaigns"]), "campaigns", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
