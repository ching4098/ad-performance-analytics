from __future__ import annotations

import http.client
import json
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tests.synthetic import CellScale, day, day_exports, ingest_day

from adperf import engine
from adperf.config import Settings
from adperf.ledger import connect_ledger
from adperf.service.app import Service

C1_MOBILE_FALLS_TO_60_PERCENT = CellScale("c1", "mobile", 21, 0.6)
C4_VOLUME_MULTIPLIER = 3
MEASURES = ["clicks", "impressions", "spend", "conversions"]


Ingest = Callable[[object, range], None]


def plain(ledger, days: range) -> None:
    for d in days:
        ingest_day(ledger, d)


def stepped(ledger, days: range) -> None:
    for d in days:
        ingest_day(ledger, d, step=C1_MOBILE_FALLS_TO_60_PERCENT)


def big_c4(ledger, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            frame = s.frame.copy()
            frame.loc[frame["campaign_id"] == "c4", MEASURES] *= C4_VOLUME_MULTIPLIER
            engine.ingest_rows(
                ledger,
                frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


@dataclass(frozen=True)
class Case:
    path: str
    ingest: Ingest
    days: int
    runs: tuple[int, ...]
    as_of: int
    approve_after_first_run: bool = False


CASES = {
    "home_ready": Case("/home", plain, 9, (8,), 8),
    "home_too_early": Case("/home", plain, 2, (1,), 1),
    "home_empty": Case("/home", plain, 0, (), 0),
    "brief_ready": Case("/recommendations?limit=2", big_c4, 9, (8,), 8),
    "brief_empty": Case("/recommendations", plain, 0, (), 0),
    "brief_followups": Case("/recommendations", big_c4, 23, (8, 15), 15, True),
    "changes_shift": Case("/changes", stepped, 28, (27,), 27),
    "changes_too_early": Case("/changes?since=" + day(4).isoformat(), plain, 7, (6,), 6),
}


def with_as_of(path: str, as_of: int) -> str:
    joiner = "&" if "?" in path else "?"
    return f"{path}{joiner}as_of={day(as_of).isoformat()}"


def approve_top_two(ledger, as_of: int) -> None:
    for pick in engine.brief(ledger, as_of=day(as_of), limit=2).items:
        engine.decide(ledger, pick.recommendation.recommendation_id, "approved", as_of=day(as_of))


def fetch(svc: Service, path: str, body: dict | None = None) -> dict:
    deadline = time.monotonic() + 120
    method = "GET" if body is None else "POST"
    while time.monotonic() < deadline:
        conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=60)
        headers = {"Authorization": f"Bearer {svc.token}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        conn.request(method, path, json.dumps(body) if body is not None else None, headers)
        response = conn.getresponse()
        reply = json.loads(response.read())
        conn.close()
        if response.status == 200:
            return reply
        time.sleep(0.2)
    raise TimeoutError(path)


def settings_in(root: Path) -> Settings:
    return Settings(
        data_dir=root / "data", service_dir=root / "state", contact="fixtures@example.com"
    )


def build(name: str) -> dict:
    case = CASES[name]
    with tempfile.TemporaryDirectory() as tmp:
        settings = settings_in(Path(tmp))
        ledger = connect_ledger(settings=settings)
        case.ingest(ledger, range(case.days))
        for i, run_day in enumerate(case.runs):
            engine.answer_run(ledger, as_of=day(run_day))
            if i == 0 and case.approve_after_first_run:
                approve_top_two(ledger, run_day)
        ledger.close()
        svc = Service(settings)
        svc.start()
        try:
            return fetch(svc, with_as_of(case.path, case.as_of))
        finally:
            svc.stop()


def decision_reply() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        settings = settings_in(Path(tmp))
        ledger = connect_ledger(settings=settings)
        big_c4(ledger, range(9))
        engine.answer_run(ledger, as_of=day(8))
        top = engine.brief(ledger, as_of=day(8), limit=1).items[0]
        ledger.close()
        svc = Service(settings)
        svc.start()
        try:
            return fetch(
                svc,
                "/decision",
                {"id": top.recommendation.recommendation_id, "verdict": "approved"},
            )
        finally:
            svc.stop()


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name in CASES:
        payload = build(name)
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)
    reply = decision_reply()
    (out / "decision_approved.json").write_text(
        json.dumps(reply, indent=2) + "\n", encoding="utf-8"
    )
    print("decision_approved", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
