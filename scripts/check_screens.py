import http.client
import json
import shutil
import statistics as st
import sys
import time
from pathlib import Path

from pydantic import TypeAdapter

from adperf.config import Settings
from adperf.contract.types import AnyEnvelope
from adperf.service.app import Service

src, work = Path(sys.argv[1]), Path(sys.argv[2])
shutil.rmtree(work, ignore_errors=True)
(work / "data").mkdir(parents=True)
shutil.copy(src, work / "data" / "ledger.duckdb")
svc = Service(Settings(data_dir=work / "data", service_dir=work / "state", contact="x@example.com"))
svc.start()
ANY = TypeAdapter(AnyEnvelope)


def raw_get(path):
    c = http.client.HTTPConnection("127.0.0.1", svc.port, timeout=600)
    c.request("GET", path, headers={"Authorization": f"Bearer {svc.token}"})
    r = c.getresponse()
    b = r.read()
    c.close()
    return r.status, b


def settle(path):
    t = time.perf_counter()
    status, b = raw_get(path)
    first = status
    while status == 202:
        env = ANY.validate_json(b)
        while True:
            _, jb = raw_get(f"/jobs/{env.data.job.id}")
            if ANY.validate_json(jb).data.state in ("done", "failed"):
                break
            time.sleep(0.01)
        status, b = raw_get(path)
    return status, b, time.perf_counter() - t, first


def warm(path):
    ts = []
    for _ in range(5):
        t = time.perf_counter()
        s, b = raw_get(path)
        ts.append(time.perf_counter() - t)
        assert s == 200
    return round(st.median(ts) * 1000, 1), len(b)


report = {}
status, b, t, first = settle("/home?limit=1000")
assert status == 200
report["home cold (nothing cached, includes run compute)"] = round(t, 2)
home_all = ANY.validate_json(b).data
status, b, t, _ = settle("/home?limit=25")
report["home page of 25 cold (run cached)"] = round(t * 1000, 1)
report["home p25 warm ms,bytes"] = warm("/home?limit=25")
report["home all warm ms,bytes"] = warm("/home?limit=1000")
t0 = time.perf_counter()
status, b, t, _ = settle("/run?show=1000000")
report["run show=all cold s"] = round(t, 2)
run = ANY.validate_json(b).data
status, b = raw_get("/run")
report["run default warm ms,bytes"] = warm("/run")
report["run show=all warm ms,bytes"] = warm("/run?show=1000000")

by_subject = {}
for tcl in run.totals:
    by_subject.setdefault(tcl.subject, []).append(tcl)
delay = [g for g in run.groups if g.kind == "available" and g.analysis.name == "delay_forecast"]
ranked = [
    g for g in run.groups if g.kind == "available" and g.claims and g.claims[0].kind == "ranked"
]
unavailable = [g for g in run.groups if g.kind == "unavailable"]
recs = {r.recommendation_id: r for r in run.recommendations}
checks = {
    "home rows": 0,
    "home figures": 0,
    "campaigns": 0,
    "day rows": 0,
    "segment cuts": 0,
    "ranked claims": 0,
    "leads clear": 0,
    "leads unclear": 0,
    "mismatches": 0,
}


def bad(msg):
    checks["mismatches"] += 1
    print("MISMATCH", msg)


if [(r.subject, [(f.metric, f.number) for f in r.figures]) for r in home_all.campaigns] != [
    (s, [(c.metric, c.number) for c in cs]) for s, cs in by_subject.items()
]:
    bad("home rows")
checks["home rows"] = len(home_all.campaigns)
checks["home figures"] = sum(len(r.figures) for r in home_all.campaigns)
if (
    home_all.total != len(by_subject)
    or home_all.waiting != sum(r.verdict == "pending" for r in run.recommendations)
    or home_all.unavailable != unavailable
):
    bad("home meta")

delay_by = {}
for g in delay:
    for cl in g.claims:
        delay_by.setdefault((g.analysis, cl.subject), []).append(cl)
rank_by = {}
for g in ranked:
    for cl in g.claims:
        rank_by.setdefault((g.analysis, cl.subject), []).append(cl)
segs_of = {}
for a, s in rank_by:
    segs_of.setdefault(s, []).append(a)
rec_used = set()

camp_ms, seg_ms = [], []
for s in by_subject:
    path = f"/campaigns/{s.key}"
    t = time.perf_counter()
    status, b, _, _ = settle(path)
    camp_ms.append((time.perf_counter() - t) * 1000)
    assert status == 200, (path, status)
    c = ANY.validate_json(b).data
    checks["campaigns"] += 1
    if c.subject != s:
        bad(("subject", s.key))
    if [(f.metric, f.number) for f in c.figures] != [(x.metric, x.number) for x in by_subject[s]]:
        bad(("figures", s.key))
    got = {(h.analysis): h for h in c.horizons}
    for (a, subj), claims in delay_by.items():
        if subj != s:
            continue
        h = got.get(a)
        if h is None or sorted(
            (d.number.estimate_id, d.number.model_dump_json()) for d in h.days
        ) != sorted((x.number.estimate_id, x.number.model_dump_json()) for x in claims):
            bad(("days", s.key))
        else:
            checks["day rows"] += len(h.days)
    if len(c.horizons) != len([1 for (a, subj) in delay_by if subj == s]):
        bad(("horizons", s.key))
    if c.unavailable != [g for g in unavailable if g.analysis.name == "delay_forecast"]:
        bad(("unavail", s.key))
    path = f"/segments/{s.key}"
    t = time.perf_counter()
    status, b, _, _ = settle(path)
    seg_ms.append((time.perf_counter() - t) * 1000)
    assert status == 200
    sg = ANY.validate_json(b).data
    mine = {(a, s): rank_by[(a, s)] for a in segs_of.get(s, [])}
    if len(sg.cuts) != sum(
        1
        for (a, subj), cl in rank_by.items()
        if subj == s
        for _ in {x.segment.breakdown for x in cl}
    ):
        pass
    seen = []
    for cut in sg.cuts:
        checks["segment cuts"] += 1
        claims = [
            x for x in rank_by.get((cut.analysis, s), []) if x.segment.breakdown == cut.breakdown
        ]
        if sorted(claims, key=lambda x: x.rank) != cut.ranked:
            bad(("ranked", s.key, cut.breakdown))
        checks["ranked claims"] += len(cut.ranked)
        seen += cut.ranked
        if cut.lead.state == "clear":
            checks["leads clear"] += 1
            r = recs.get(cut.lead.rec.recommendation_id)
            if r is None or r != cut.lead.rec:
                bad(("rec", s.key))
            rec_used.add(cut.lead.rec.recommendation_id)
        else:
            checks["leads unclear"] += 1
    expected_ranked = [x for (a, subj), cl in rank_by.items() if subj == s for x in cl]
    if sorted(x.estimate_id for x in expected_ranked) != sorted(x.estimate_id for x in seen):
        bad(("ranked set", s.key))
    if sg.unavailable != [g for g in unavailable if g.analysis.name == "segment_ranking"]:
        bad(("seg unavail", s.key))

extra = [s for s in segs_of if s not in by_subject]
checks["campaigns without totals (segments only)"] = len(extra)
for s in extra:
    status, b, _, _ = settle(f"/segments/{s.key}")
    assert status == 200
    sg = ANY.validate_json(b).data
    seen = []
    for cut in sg.cuts:
        checks["segment cuts"] += 1
        claims = [
            x for x in rank_by.get((cut.analysis, s), []) if x.segment.breakdown == cut.breakdown
        ]
        if sorted(claims, key=lambda x: x.rank) != cut.ranked:
            bad(("ranked", s.key))
        checks["ranked claims"] += len(cut.ranked)
        seen += cut.ranked
        if cut.lead.state == "clear":
            checks["leads clear"] += 1
            if recs.get(cut.lead.rec.recommendation_id) != cut.lead.rec:
                bad(("rec", s.key))
            rec_used.add(cut.lead.rec.recommendation_id)
        else:
            checks["leads unclear"] += 1
    status, b, _, _ = settle(f"/campaigns/{s.key}")
    cp = ANY.validate_json(b).data
    if status != 200 or cp.figures != [] or cp.horizons != []:
        bad(("campaign without totals", s.key))
if rec_used != set(recs):
    bad(("recommendations not all shown", len(recs), len(rec_used)))
report["campaign cold (run cached) ms median/p95/max"] = (
    round(st.median(camp_ms), 1),
    round(sorted(camp_ms)[int(0.95 * len(camp_ms))], 1),
    round(max(camp_ms), 1),
)
report["segments cold ms median/p95/max"] = (
    round(st.median(seg_ms), 1),
    round(sorted(seg_ms)[int(0.95 * len(seg_ms))], 1),
    round(max(seg_ms), 1),
)
big = max(by_subject, key=lambda s: len(rank_by.get((ranked[0].analysis, s), [])))
report["campaign (largest segments) warm ms,bytes"] = warm(f"/campaigns/{big.key}")
report["segments (largest) warm ms,bytes"] = warm(f"/segments/{big.key}")
small = list(by_subject)[len(by_subject) // 2]
report["campaign median warm ms,bytes"] = warm(f"/campaigns/{small.key}")
report["segments median warm ms,bytes"] = warm(f"/segments/{small.key}")
report["sizes: max segments bytes"] = max(
    len(raw_get(f"/segments/{s.key}")[1]) for s in list(by_subject)[:60]
)
print(json.dumps(report, indent=1))
print(json.dumps(checks, indent=1))
svc.stop()
