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
IMPRESSIONS_FOR_A_TIE = 20
C4_DESKTOP_SHARE = 0.002
WHY_OF_C1_CONVERSIONS = "/why/{c1.conversions}"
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


def uneven(ledger, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            frame = s.frame.copy()
            if s.breakdown != engine.TOTAL:
                campaign, device = frame["campaign_id"], frame["device"]
                frame = frame[~((campaign == "c2") & (device == "desktop"))].copy()
                close = (frame["campaign_id"] == "c3") & (frame["device"] == "desktop")
                frame.loc[close, "impressions"] = frame.loc[close, "clicks"] * IMPRESSIONS_FOR_A_TIE
                thin = (frame["campaign_id"] == "c4") & (frame["device"] == "desktop")
                frame.loc[thin, MEASURES] *= C4_DESKTOP_SHARE
            engine.ingest_rows(
                ledger,
                frame,
                platform=s.platform,
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=s.source_file,
            )


DAILY_RUNS = tuple(range(8, 28))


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
    "campaign_early": Case("/campaigns/c1", plain, 9, (8,), 8),
    "segments_clear": Case("/segments/c1", plain, 9, (8,), 8),
    "readiness_early": Case("/readiness", plain, 9, (8,), 8),
    "readiness_empty": Case("/readiness", plain, 0, (), 0),
    "why_uncalibrated": Case(WHY_OF_C1_CONVERSIONS, plain, 9, (8,), 8),
    "track_record_empty": Case("/track-record", plain, 9, (8,), 8),
    "segments_too_close": Case("/segments/c3", uneven, 9, (8,), 8),
    "segments_thin": Case("/segments/c4", uneven, 9, (8,), 8),
    "segments_alone": Case("/segments/c2", uneven, 9, (8,), 8),
    "track_record_scored": Case("/track-record", plain, 28, DAILY_RUNS, 27),
    "why_calibrated": Case(WHY_OF_C1_CONVERSIONS, plain, 28, DAILY_RUNS, 27),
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


def resolved(svc: Service, path: str, as_of: int) -> str:
    if WHY_OF_C1_CONVERSIONS in path:
        campaign = fetch(svc, with_as_of("/campaigns/c1", as_of))
        figure = next(f for f in campaign["data"]["figures"] if f["metric"] == "conversions")
        return path.replace("{c1.conversions}", figure["number"]["estimate_id"])
    return with_as_of(path, as_of)


def world(case: Case) -> tuple:
    return (case.ingest, case.days, case.runs, case.approve_after_first_run)


def build_all(names: list[str] | None = None) -> dict[str, dict]:
    wanted = {n: CASES[n] for n in (names or CASES)}
    worlds: dict[tuple, list[str]] = {}
    for name, case in wanted.items():
        worlds.setdefault(world(case), []).append(name)
    built: dict[str, dict] = {}
    for members in worlds.values():
        first = wanted[members[0]]
        with tempfile.TemporaryDirectory() as tmp:
            settings = settings_in(Path(tmp))
            ledger = connect_ledger(settings=settings)
            first.ingest(ledger, range(first.days))
            for i, run_day in enumerate(first.runs):
                engine.answer_run(ledger, as_of=day(run_day))
                if i == 0 and first.approve_after_first_run:
                    approve_top_two(ledger, run_day)
            ledger.close()
            svc = Service(settings)
            svc.start()
            try:
                for name in members:
                    case = wanted[name]
                    built[name] = fetch(svc, resolved(svc, case.path, case.as_of))
            finally:
                svc.stop()
    return built


def build(name: str) -> dict:
    return build_all([name])[name]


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
    for name, payload in build_all().items():
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)
    reply = decision_reply()
    (out / "decision_approved.json").write_text(
        json.dumps(reply, indent=2) + "\n", encoding="utf-8"
    )
    print("decision_approved", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
