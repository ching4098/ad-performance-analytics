from __future__ import annotations

import pandas as pd

from adperf import engine
from adperf.config import get_settings
from adperf.ledger import Mode, open_ledger
from tests import synthetic
from tests.synthetic import day, ingest_day

DAYS = 28
ALL_CAMPAIGNS = dict(synthetic.CAMPAIGNS)


def _groupbys_in_a_changes_run(tmp_path, monkeypatch, campaigns: int) -> tuple[int, int]:
    monkeypatch.setattr(synthetic, "CAMPAIGNS", dict(list(ALL_CAMPAIGNS.items())[:campaigns]))
    monkeypatch.setenv("ADPERF_DATA_DIR", str(tmp_path / f"data{campaigns}"))
    get_settings.cache_clear()
    con = open_ledger(get_settings(), Mode.read).con
    try:
        for d in range(DAYS):
            ingest_day(con, d)
        calls: list[int] = []
        original = pd.DataFrame.groupby

        def counted(self, *args, **kwargs):
            calls.append(1)
            return original(self, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(pd.DataFrame, "groupby", counted)
            report = engine.changes(con, as_of=day(DAYS - 1))
        return len(calls), len(report.campaigns)
    finally:
        con.close()


def test_a_changes_run_does_not_group_a_frame_once_per_campaign(settings, tmp_path, monkeypatch):
    few_calls, few_campaigns = _groupbys_in_a_changes_run(tmp_path, monkeypatch, 2)
    many_calls, many_campaigns = _groupbys_in_a_changes_run(tmp_path, monkeypatch, 4)

    assert (few_campaigns, many_campaigns) == (2, 4)
    assert many_calls == few_calls
