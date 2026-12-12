from __future__ import annotations

import csv
import http.client
import io
import json
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from tests.synthetic import CellScale, day, day_exports, ingest_day

from adperf import engine
from adperf.config import Settings
from adperf.contract.types import (
    CampaignPayload,
    CapabilitiesPayload,
    ChangesPayload,
    Computing,
    Envelope,
    Failed,
    HomePayload,
    SegmentsPayload,
    StaleAnswer,
    TrackRecordPayload,
)
from adperf.ledger import Mode, open_ledger
from adperf.service import say
from adperf.service.app import Service
from adperf.service.jobs import JobRecord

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


def breakdown_only(ledger, days: range) -> None:
    for d in days:
        for s in day_exports(d):
            if s.breakdown == engine.TOTAL:
                continue
            engine.ingest_rows(
                ledger,
                s.frame,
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
    pinned: bool = False


CASES = {
    "home_ready": Case("/home", plain, 9, (8,), 8),
    "home_too_early": Case("/home", plain, 2, (1,), 1),
    "home_no_uploads": Case("/home", plain, 0, (), 0),
    "home_no_totals": Case("/home", breakdown_only, 9, (), 8),
    "brief_ready": Case("/recommendations?limit=2", big_c4, 9, (8,), 8),
    "brief_followups": Case("/recommendations", big_c4, 23, (8, 15), 15, True),
    "brief_decided": Case("/recommendations?limit=2", big_c4, 9, (8,), 8, True),
    "changes_shift": Case("/changes", stepped, 28, (27,), 27),
    "changes_too_early": Case("/changes?since=" + day(4).isoformat(), plain, 7, (6,), 6),
    "campaign_early": Case("/campaigns/c1", plain, 9, (8,), 8),
    "segments_clear": Case("/segments/c1", plain, 9, (8,), 8),
    "readiness_early": Case("/readiness", plain, 9, (8,), 8),
    "run_ready": Case("/run", plain, 9, (8,), 8),
    "uploads_ready": Case("/uploads", plain, 9, (8,), 8),
    "uploads_no_uploads": Case("/uploads", plain, 0, (), 0, pinned=True),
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
            ledger = open_ledger(settings, Mode.read).con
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
                    reply = fetch(svc, resolved(svc, case.path, case.as_of))
                    if case.pinned:
                        reply = {**reply, "as_of": day(case.as_of).isoformat()}
                    built[name] = reply
            finally:
                svc.stop()
    return built


def build(name: str) -> dict:
    return build_all([name])[name]


def decision_replies() -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        settings = settings_in(Path(tmp))
        ledger = open_ledger(settings, Mode.read).con
        big_c4(ledger, range(9))
        engine.answer_run(ledger, as_of=day(8))
        top = engine.brief(ledger, as_of=day(8), limit=1).items[0]
        ledger.close()
        svc = Service(settings)
        svc.start()
        rid = top.recommendation.recommendation_id
        try:
            return {
                "decision_approved": fetch(svc, "/decision", {"id": rid, "verdict": "approved"}),
                "decision_already_recorded": fetch(
                    svc, "/decision", {"id": rid, "verdict": "approved"}
                ),
                "decision_undone": fetch(svc, "/decision", {"id": rid, "verdict": "pending"}),
            }
        finally:
            svc.stop()


EXPORT_KNOWN_AT = date(2026, 3, 2)
EXPORT_FIRST_DAY = date(2026, 2, 23)
EXPORT_DAYS = 8
EXPORT_CAMPAIGNS = (("c1", "Spring Sale", 1200, 30.0), ("c2", "Autumn Drive", 800, 20.0))
EXPORT_HEADER = [
    "Day",
    "Campaign name",
    "Campaign ID",
    "Impressions",
    "Link clicks",
    "Amount spent (JPY)",
    "Purchases",
    "Reach",
]
AUDIENCES = (("lookalike", 0.6), ("retarget", 0.4))


def export_csv(kind: str) -> str:
    split = kind in ("blocked", "mapped")
    header = [*EXPORT_HEADER[:-1], "Audience", "Reach"] if split else EXPORT_HEADER
    rows = []
    for i in range(EXPORT_DAYS):
        when = (EXPORT_FIRST_DAY + timedelta(days=i)).isoformat()
        for cid, name, impressions, spend in EXPORT_CAMPAIGNS:
            for audience, share in AUDIENCES if split else (("", 1.0),):
                cells = [
                    when,
                    name,
                    cid,
                    round(impressions * share) + i * 10,
                    round(impressions * share / 20),
                    round(spend * share * 100),
                    round(3 * share) + i % 2,
                ]
                if split:
                    cells.append(audience)
                cells.append(round(impressions * share * 0.7))
                rows.append(cells)
    if kind == "warning":
        rows[3][6] = "about 3"
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


EXPORT_KINDS = ("clean", "warning", "blocked")
EXPORT_NAMES = {k: f"meta-{k}.csv" for k in EXPORT_KINDS}


def post(svc: Service, path: str, body: dict) -> tuple[int, dict]:
    conn = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=60)
    conn.request(
        "POST",
        path,
        json.dumps(body),
        {"Authorization": f"Bearer {svc.token}", "Content-Type": "application/json"},
    )
    response = conn.getresponse()
    reply = json.loads(response.read())
    conn.close()
    return response.status, reply


def preview_request(file: Path, dimensions: dict[str, str] | None = None) -> dict:
    return {
        "path": str(file),
        "platform": "auto",
        "known_at": EXPORT_KNOWN_AT.isoformat(),
        "dimensions": dimensions or {},
    }


def pinned_to_known_at(reply: dict) -> dict:
    return {**reply, "as_of": EXPORT_KNOWN_AT.isoformat()}


def wait_for_job(svc: Service, job_id: str) -> dict:
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        reply = fetch(svc, f"/jobs/{job_id}")
        if reply["data"]["state"] in ("done", "failed"):
            return reply
        time.sleep(0.2)
    raise TimeoutError(job_id)


def write_exports(directory: Path) -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = {kind: directory / name for kind, name in EXPORT_NAMES.items()}
    for kind, path in paths.items():
        path.write_text(export_csv(kind), encoding="utf-8", newline="")
    return paths


def upload_cases() -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        settings = settings_in(root)
        open_ledger(settings, Mode.read).con.close()
        files = write_exports(root / "exports")
        svc = Service(settings)
        svc.start()
        try:
            built = {
                f"upload_preview_{kind}": post(
                    svc, "/uploads/preview", preview_request(files[kind])
                )[1]
                for kind in EXPORT_KINDS
            }
            built["upload_preview_mapped"] = post(
                svc,
                "/uploads/preview",
                preview_request(files["blocked"], {"x_audience": "Audience"}),
            )[1]
            clean = post(svc, "/uploads/preview", preview_request(files["clean"]))[1]
            status, queued = post(svc, "/uploads/commit", {"upload_id": clean["data"]["upload_id"]})
            assert status == 202, queued
            built["upload_commit_queued"] = pinned_to_known_at(queued)
            built["upload_commit_done"] = pinned_to_known_at(
                wait_for_job(svc, queued["data"]["id"])
            )
            built["upload_preview_already_loaded"] = post(
                svc, "/uploads/preview", preview_request(files["clean"])
            )[1]
            built["upload_committed"] = built["upload_commit_done"]["data"]["result"]
            hello = fetch(svc, "/hello")
            hello["data"]["service_id"] = PINNED_SERVICE_ID
            built["hello"] = pinned_to_known_at(hello)
            built["jobs"] = pinned_to_known_at(fetch(svc, "/jobs"))
            built["events"] = pinned_to_known_at(fetch(svc, "/events?after=0"))
            return built
        finally:
            svc.stop()


PINNED_SERVICE_ID = "0000000000000000"
VERSION_AS_OF = 8


def version_case() -> dict:
    return json.loads(engine.version_view(day(VERSION_AS_OF)).model_dump_json())


STALE_SCREENS = {
    "state_stale_changes": ("changes", ChangesPayload, "changes_shift"),
    "state_stale_campaign": ("campaign", CampaignPayload, "campaign_early"),
    "state_stale_segments": ("segments", SegmentsPayload, "segments_clear"),
    "state_stale_record": ("track-record", TrackRecordPayload, "track_record_scored"),
    "state_stale_data": ("capabilities", CapabilitiesPayload, "readiness_early"),
}


def state_cases(home: dict, others: dict[str, dict]) -> dict[str, dict]:
    def job(state: str, detail=None):
        record = JobRecord("j1", "recompute", lambda con: None, "recompute", "home", state=state)
        record.detail = detail
        return record.wire()

    def wrap(data, command: str = "home", base: dict = home) -> dict:
        envelope = Envelope(
            contract=base["contract"],
            command=command,
            as_of=date.fromisoformat(base["as_of"]),
            data=data,
        )
        return json.loads(envelope.model_dump_json())

    answer = Envelope[HomePayload].model_validate_json(json.dumps(home))
    failure = job("failed", say.failed("The recompute did not finish."))
    cases = {
        "state_computing": wrap(Computing(state="computing", job=job("running"))),
        "state_stale": wrap(StaleAnswer(state="stale", job=job("queued"), answer=answer)),
        "state_failed": wrap(Failed(state="failed", job=failure, say=failure.say)),
    }
    for name, (command, model, source) in STALE_SCREENS.items():
        base = others[source]
        held = Envelope[model].model_validate_json(json.dumps(base))
        cases[name] = wrap(
            StaleAnswer(state="stale", job=job("queued"), answer=held), command, base
        )
    return cases


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, payload in build_all().items():
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)
    for name, payload in upload_cases().items():
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)
    (out / "version.json").write_text(json.dumps(version_case(), indent=2) + "\n", encoding="utf-8")
    print("version", file=sys.stderr)
    home = json.loads((out / "home_ready.json").read_text(encoding="utf-8"))
    others = {
        source: json.loads((out / f"{source}.json").read_text(encoding="utf-8"))
        for _, _, source in STALE_SCREENS.values()
    }
    for name, payload in state_cases(home, others).items():
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)
    write_exports(out / "exports")
    for name, payload in decision_replies().items():
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(name, file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
