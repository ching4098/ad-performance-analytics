from __future__ import annotations

import dataclasses
import threading
import time

import pytest

from adperf import engine
from adperf.contract.types import (
    CampaignPayload,
    Clear,
    Computing,
    Failed,
    FinishedJob,
    HomePayload,
    SegmentsPayload,
    StaleAnswer,
    Unclear,
)
from adperf.service.app import Service
from adperf.service.jobs import Done
from tests import synthetic
from tests.synthetic import CAMPAIGNS, IMPRESSIONS_PER_CLICK, Campaign, day, ingest_day
from tests.test_service import AS_OF, Client, engine_ledger


@pytest.fixture
def start(settings, tmp_path):
    started: list[Service] = []

    def make(*, warm: bool = True) -> Client:
        ledger = engine_ledger(settings)
        for d in range(9):
            ingest_day(ledger, d)
        if warm:
            engine.answer_run(ledger, as_of=day(8))
        ledger.close()
        svc = Service(settings.model_copy(update={"service_dir": tmp_path / "state"}))
        svc.start()
        started.append(svc)
        return Client(svc)

    yield make
    for svc in started:
        svc.stop()


def read(c: Client, path: str):
    status, env = c.get(path)
    if status == 202:
        c.until_job_done(env.data.job.id)
        status, env = c.get(path)
    assert status == 200, path
    return env


def run_of(c: Client):
    return read(c, f"/run?as_of={AS_OF}&show=1000").data


def test_home_lists_every_campaign_with_the_numbers_the_run_logged(start):
    c = start()
    run = run_of(c)

    env = read(c, f"/home?as_of={AS_OF}")

    assert env.command == "home"
    assert isinstance(env.data, HomePayload)
    assert env.data.total == 4
    assert [row.subject.key for row in env.data.campaigns] == ["c1", "c2", "c3", "c4"]
    wanted = [(t.subject.key, t.metric, t.number) for t in run.totals]
    got = [(row.subject.key, f.metric, f.number) for row in env.data.campaigns for f in row.figures]
    assert got == wanted
    assert env.data.waiting == len(run.recommendations) == 4
    assert env.data.unavailable == [g for g in run.groups if g.kind == "unavailable"]
    assert [f.metric for f in env.data.campaigns[0].figures] == ["conversions", "cpa"]


def test_home_is_one_page_of_the_campaigns_the_run_orders(start):
    c = start()
    run = run_of(c)
    order = list(dict.fromkeys(t.subject.key for t in run.totals))

    page = read(c, f"/home?as_of={AS_OF}&limit=2&offset=1").data

    assert page.total == 4
    assert [row.subject.key for row in page.campaigns] == order[1:3]
    assert read(c, f"/home?as_of={AS_OF}&limit=2&offset=9").data.campaigns == []
    for query in ("limit=0", "limit=x", "offset=-1"):
        assert c.get(f"/home?as_of={AS_OF}&{query}")[0] == 400


def test_home_from_a_cold_ledger_computes_the_run_first(start):
    c = start(warm=False)

    status, env = c.get(f"/home?as_of={AS_OF}")

    assert status == 202
    assert isinstance(env.data, Computing)
    job = c.until_job_done(env.data.job.id)
    assert isinstance(job, FinishedJob)
    assert job.result.command == "home"
    assert c.get(f"/home?as_of={AS_OF}")[0] == 200
    assert c.get(f"/run?as_of={AS_OF}")[0] == 200


def test_home_counts_a_recommendation_as_waiting_until_it_is_decided(start):
    c = start()
    run = run_of(c)
    assert read(c, f"/home?as_of={AS_OF}").data.waiting == 4

    status, _ = c.post(
        "/decision",
        {"id": run.recommendations[0].recommendation_id, "verdict": "approved", "as_of": AS_OF},
    )
    assert status == 200

    assert read(c, f"/home?as_of={AS_OF}").data.waiting == 3


def test_a_campaign_shows_its_totals_and_each_day_the_run_forecast(start):
    c = start()
    run = run_of(c)

    env = read(c, f"/campaigns/c2?as_of={AS_OF}")

    assert env.command == "campaign"
    data = env.data
    assert isinstance(data, CampaignPayload)
    assert data.subject.key == "c2"
    assert data.subject.name == "C2"
    assert [(f.metric, f.number) for f in data.figures] == [
        (t.metric, t.number) for t in run.totals if t.subject.key == "c2"
    ]
    forecasts = next(
        g for g in run.groups if g.kind == "available" and g.analysis.name == "delay_forecast"
    )
    mine = [x for x in forecasts.claims if x.subject.key == "c2"]
    assert len(data.horizons) == 1
    days = data.horizons[0]
    assert days.analysis == forecasts.analysis
    assert days.title == forecasts.title
    assert [d.number for d in days.days] == [x.number for x in mine] or sorted(
        d.number.estimate_id for d in days.days
    ) == sorted(x.number.estimate_id for x in mine)
    assert [d.day for d in days.days] == sorted(d.day for d in days.days)
    assert len({d.day for d in days.days}) == len(days.days) == len(mine)
    assert all(d.number.resolves_on > d.day for d in days.days)
    assert [g.analysis.name for g in data.unavailable] == ["delay_forecast"]
    assert data.unavailable[0] in run.groups


def test_a_campaign_the_ledger_does_not_know_is_not_found_and_queues_nothing(start):
    c = start()
    before = c.get("/jobs")[1].data.jobs

    status, env = c.get(f"/campaigns/nope?as_of={AS_OF}")

    assert status == 404
    assert env.data.code == "service.no_such_campaign"
    assert c.get(f"/segments/nope?as_of={AS_OF}")[0] == 404
    assert c.get("/jobs")[1].data.jobs == before


def test_segments_rank_each_cut_and_name_the_clear_lead_the_run_recommended(start):
    c = start()
    run = run_of(c)

    env = read(c, f"/segments/c3?as_of={AS_OF}")

    assert env.command == "segments"
    data = env.data
    assert isinstance(data, SegmentsPayload)
    assert data.subject.key == "c3"
    assert [(cut.breakdown, cut.metric) for cut in data.cuts] == [("device", "ctr")]
    cut = data.cuts[0]
    ranking = next(
        g
        for g in run.groups
        if g.kind == "available" and g.analysis == cut.analysis and g.claims[0].kind == "ranked"
    )
    assert cut.title == ranking.title
    assert [r.rank for r in cut.ranked] == [1, 2]
    assert cut.ranked == sorted(
        (x for x in ranking.claims if x.subject.key == "c3"), key=lambda x: x.rank
    )
    rec = next(r for r in run.recommendations if "C3" in r.say.text)
    assert isinstance(cut.lead, Clear)
    assert cut.lead.rec == rec
    assert [g.analysis.name for g in data.unavailable] == ["segment_ranking"]
    assert data.unavailable[0] in run.groups


def test_a_decision_shows_on_the_segment_lead_without_recomputing(start):
    c = start()
    run = run_of(c)
    rec = next(r for r in run.recommendations if "C3" in r.say.text)
    assert read(c, f"/segments/c3?as_of={AS_OF}").data.cuts[0].lead.rec.verdict == "pending"

    assert (
        c.post("/decision", {"id": rec.recommendation_id, "verdict": "rejected", "as_of": AS_OF})[0]
        == 200
    )

    status, env = c.get(f"/segments/c3?as_of={AS_OF}")
    assert status == 200
    assert env.data.cuts[0].lead.rec.verdict == "rejected"


def test_equal_click_rates_are_too_close_to_call(start, monkeypatch):
    monkeypatch.setitem(IMPRESSIONS_PER_CLICK, "desktop", IMPRESSIONS_PER_CLICK["mobile"])
    c = start()
    run = run_of(c)

    cut = read(c, f"/segments/c1?as_of={AS_OF}").data.cuts[0]

    assert run.recommendations == []
    assert isinstance(cut.lead, Unclear)
    assert cut.lead.why == "too_close"
    assert cut.lead.say.code == "lead.too_close"
    assert "too close to call" in cut.lead.say.text
    assert "C1" in cut.lead.say.text
    assert [r.rank for r in cut.ranked] == [1, 2]


def test_a_campaign_with_too_few_clicks_is_too_thin_to_call(start, monkeypatch):
    monkeypatch.setitem(CAMPAIGNS, "c1", Campaign(1, CAMPAIGNS["c1"].cvr_by_device))
    c = start()

    cut = read(c, f"/segments/c1?as_of={AS_OF}").data.cuts[0]
    other = read(c, f"/segments/c2?as_of={AS_OF}").data.cuts[0]

    assert isinstance(cut.lead, Unclear)
    assert cut.lead.why == "thin"
    assert "too little data" in cut.lead.say.text
    assert isinstance(other.lead, Clear)


def test_a_screen_answer_is_stale_after_an_upload_and_fresh_once_recomputed(start):
    c = start()
    for path in ("home", "campaigns/c1", "segments/c1"):
        before = read(c, f"/{path}")
        assert c.get(f"/{path}")[0] == 200
        assert before.as_of == day(8)

    written = c.svc.jobs.submit(
        "commit_upload", lambda con: (ingest_day(con, 9), Done(None))[1], reason="upload"
    )
    assert written.finished.wait(30)

    for path in ("home", "campaigns/c1", "segments/c1"):
        status, env = c.get(f"/{path}")
        assert status == 202, path
        assert isinstance(env.data, StaleAnswer)
        assert env.data.answer.command == path.split("/")[0].replace("campaigns", "campaign")
        c.until_job_done(env.data.job.id)
        status, env = c.get(f"/{path}")
        assert status == 200
        assert env.as_of == day(9)


def test_a_failing_screen_is_reported_and_not_retried(start, monkeypatch):
    c = start()
    calls: list[str] = []
    real = engine.answer

    def failing(con, plan):
        if plan.question.command != "segments":
            return real(con, plan)
        calls.append(plan.question.identity)
        raise RuntimeError("the lead broke")

    monkeypatch.setattr(engine, "answer", failing)
    status, env = c.get(f"/segments/c1?as_of={AS_OF}")
    assert status == 202
    assert c.until_job_done(env.data.job.id).state == "failed"

    for _ in range(2):
        status, env = c.get(f"/segments/c1?as_of={AS_OF}")
        assert status == 500
        assert isinstance(env.data, Failed)
        assert "the lead broke" in env.data.say.text
    assert len(calls) == 1
    assert c.get(f"/segments/c2?as_of={AS_OF}")[0] == 202


def test_a_cached_screen_does_not_wait_on_a_running_write(start):
    c = start()
    read(c, f"/campaigns/c1?as_of={AS_OF}")
    gate = threading.Event()
    c.svc.jobs.submit(
        "recompute", lambda con: (gate.wait(60), Done(None, changed=False))[1], reason="recompute"
    )
    try:
        began = time.monotonic()
        status, _ = c.get(f"/campaigns/c1?as_of={AS_OF}")
        assert status == 200
        assert time.monotonic() - began < 5
    finally:
        gate.set()


def test_a_campaign_with_no_data_by_the_asked_day_is_not_found_and_queues_nothing(start):
    c = start()
    before = c.get("/jobs")[1].data.jobs

    for path, command in (("campaigns", "campaign"), ("segments", "segments")):
        status, env = c.get(f"/{path}/c1?as_of={day(-1)}")
        assert status == 404, path
        assert env.command == command
        assert env.data.code == "service.no_such_campaign"
        assert str(day(-1)) in env.data.text
    assert c.get("/jobs")[1].data.jobs == before


class _Older:
    def __init__(self, inner):
        self.inner = inner

    @property
    def key(self):
        return dataclasses.replace(self.inner.key, version=self.inner.key.version - 1)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def test_a_day_logged_only_by_older_analysis_versions_still_answers_a_campaign_it_has(start):
    c = start()

    def log_older(con):
        engine.run(con, as_of=day(7), analyses=tuple(_Older(a) for a in engine.ANALYSES))
        con.execute("DELETE FROM engine.estimates WHERE entity_key = 'c1' AND as_of = ?", [day(7)])
        return Done(None)

    assert c.svc.jobs.submit("recompute", log_older, reason="recompute").finished.wait(120)

    assert read(c, f"/campaigns/c1?as_of={day(7)}").data.subject.key == "c1"


def test_a_campaign_missing_from_a_day_that_was_run_is_not_found_and_queues_nothing(start):
    c = start()

    def drop(con):
        engine.answer_run(con, as_of=day(7))
        con.execute("DELETE FROM engine.estimates WHERE entity_key = 'c1' AND as_of = ?", [day(7)])
        return Done(None)

    assert c.svc.jobs.submit("recompute", drop, reason="recompute").finished.wait(120)
    before = c.get("/jobs")[1].data.jobs

    for path in ("campaigns", "segments"):
        status, env = c.get(f"/{path}/c1?as_of={day(7)}")
        assert status == 404, path
        assert env.data.code == "service.no_such_campaign"
    assert c.get("/jobs")[1].data.jobs == before
    assert read(c, f"/campaigns/c1?as_of={AS_OF}").data.subject.key == "c1"


def test_a_cut_with_one_ranked_segment_has_no_one_to_lead_over(start, monkeypatch):
    real = synthetic.day_exports

    def only_mobile_for_c1(d, **kw):
        exports = real(d, **kw)
        for s in exports:
            if s.breakdown == engine.Breakdown(("device",)):
                keep = ~((s.frame["campaign_id"] == "c1") & (s.frame["device"] == "desktop"))
                object.__setattr__(s, "frame", s.frame[keep])
        return exports

    monkeypatch.setattr(synthetic, "day_exports", only_mobile_for_c1)
    c = start()

    cut = read(c, f"/segments/c1?as_of={AS_OF}").data.cuts[0]

    assert [r.rank for r in cut.ranked] == [1]
    assert isinstance(cut.lead, Unclear)
    assert cut.lead.why == "alone"
    assert cut.lead.say.code == "lead.alone"


def test_a_second_account_sharing_a_cached_campaign_id_is_not_found_and_queues_nothing(start):
    c = start()
    read(c, f"/campaigns/c1?as_of={AS_OF}")
    read(c, f"/segments/c1?as_of={AS_OF}")

    def second_account(con):
        for s in synthetic.day_exports(9):
            engine.ingest_rows(
                con,
                s.frame,
                platform="google_ads",
                breakdown=s.breakdown,
                known_at=s.known_at,
                source_file=f"other_{s.source_file}",
            )
        engine.answer_run(con, as_of=day(9))
        return Done(None)

    assert c.svc.jobs.submit("recompute", second_account, reason="recompute").finished.wait(120)
    before = c.get("/jobs")[1].data.jobs

    for path in ("campaigns", "segments"):
        status, env = c.get(f"/{path}/c1?as_of={AS_OF}")
        assert status == 404, path
        assert env.data.code == "service.no_such_campaign"
        assert "several campaigns share the id" in env.data.text
    assert c.get("/jobs")[1].data.jobs == before
