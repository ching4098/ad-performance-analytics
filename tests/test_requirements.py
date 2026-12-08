from __future__ import annotations

from datetime import date

from adperf import engine
from adperf.engine._capability import CutProfile, DataProfile, Scope, has, min_events
from adperf.engine._types import Breakdown


def _profile(present: frozenset[str], conversions: float) -> tuple[DataProfile, Scope]:
    breakdown = Breakdown.parse("device")
    cut = CutProfile(
        breakdown=breakdown,
        level="campaign",
        entities=3,
        segments=4,
        days=30,
        present=present,
        clicks=900.0,
        conversions=conversions,
        median_events_per_cell=20.0,
    )
    prof = DataProfile(
        as_of=date(2026, 1, 31),
        snapshot_id="s",
        date_min=date(2026, 1, 1),
        date_max=date(2026, 1, 31),
        cuts=(cut,),
        restated_conversions_by_age={},
        max_restated_age=0,
        currencies=frozenset(),
    )
    return prof, Scope(breakdown, "campaign")


def test_a_cut_without_conversions_is_missing_the_column_not_short_of_events():
    prof, scope = _profile(frozenset({"clicks", "impressions"}), 0.0)
    reasons = [
        m.code
        for r in (has("conversions", "impressions"), min_events("conversions", 100.0))
        if (m := r.check(prof, scope))
    ]
    assert reasons == [engine.Reason.MISSING_COLUMN]


def test_a_cut_with_few_conversions_is_short_of_events():
    prof, scope = _profile(frozenset({"clicks", "conversions"}), 40.0)
    unmet = min_events("conversions", 100.0).check(prof, scope)
    assert unmet is not None and unmet.code == engine.Reason.TOO_FEW_EVENTS


def test_the_missing_column_sentence_names_the_breakdown_that_lacks_it():
    prof, scope = _profile(frozenset({"clicks", "impressions"}), 0.0)
    unmet = has("conversions").check(prof, scope)
    assert unmet is not None
    say, _ = engine.say.unmet(unmet)
    assert say.text == "The export broken down by device has no conversions column."
