# Final numbers: say so, and answer (6 Dec 2026)

When a source's numbers are already final, no late conversions will arrive and there is nothing to learn about delay. The Conjura replay (`2026-11-conjura-replay.md`) showed two confusing behaviours. With each day uploaded once, the delay forecast and campaign totals refused to run and told the user to upload again, which would not help if the numbers were final. With restated final numbers, they answered with a forecast, a range and "still missing late conversions" for days that were complete.

## Answer

`delay_forecast@3` and `campaign_total@2` answer exactly, and say so, once the engine has seen restated days that did not change. A single upload now says what the engine cannot know and what would settle it.

| | Before | After |
|---|---|---|
| Conjura, each day uploaded once (4 series, 45 days) | Refused: "Needs the same dates uploaded again 7 or more days after delivery ... the engine learns how late conversions arrive from what changed." | Still no answer, because finality is not yet seen. The text says: "Every date has been uploaded once, so the engine cannot tell whether late conversions are still arriving or the numbers are already final. Upload the same dates again 7 or more days after delivery, holding 200+ conversions in all: if they have not changed, the engine reports the numbers as final; if they grew, it forecasts the late ones." |
| Conjura, restated (same 4 series) | "about 719 conversions by day 7 (early forecast; 80% range 719 to 792). 719 so far." with the caveat "Recent days are still missing late conversions." | "719 conversions, final. No late conversions are expected." Range width 0 (was 0.19 to 0.22 of the point before calibration acted). |
| Conjura 20 series, 120 days, restated | 208 to 214 scored forecasts per age, coverage 100%, range width about 0.03 of the point after calibration | Same 208 to 214, coverage 100%, actual sum equals forecast sum (33,415 to 33,478 per age; 223,095 for totals), range width 0 |
| Criteo (30 days, 217,164 scored forecasts) | 80.13% weighted corrected coverage | 80.13%, same 20 scorecard rows, same counts. Four median errors differ in the 16th digit |
| GA4 (91 days, 4,393 scored forecasts) | 78.58% weighted corrected coverage | 78.58%, same 17 rows, same counts. One error differs in the 16th digit |

## How the engine can know

Nothing in a single upload separates final numbers from numbers not yet uploaded again. The rows are the same. Three ways to tell were considered.

1. **Infer it from restated days.** A platform is final at horizon h when its dates that were uploaded again, with a version at least h days after delivery, hold at least 200 conversions in the first version and no cell moved between the first and the latest version. The engine decides this fresh on every run. It claims only what it has seen.
2. **Declare it on the source.** `conjura_mmm` could carry a "final" property. But the publisher does not name the collection system, so the claim rests on the file's description. A wrong claim makes every answer exact for days that later grow, and nothing would notice until scoring caught it.
3. **Declare it on upload** (a flag). It needs a new ledger column, a migration and a change to three signatures, and it can be wrong in the same way.

The first is shipped. Its cost is that a single upload cannot be called final. The refusal now says why, and the next step it names, uploading the same dates again, is the step that settles the question. Option 2 or 3 could be added later if single-upload finals matter, and calibration's scoring would be the check on a wrong declaration.

**The evidence separates real delays from final data by a wide margin.** The table counts cells uploaded again, from the first version to the latest one at least 7 days after delivery (the cell definition the code uses). Conjura moved in none of its 39 cells (553 conversions, growth 0). GA4 moved in 286 of 552 cells (2,248 to 3,283 conversions, up 46.0%). Criteo moved in 10,029 of 16,024 cells (152,640 to 259,774 conversions, up 70.2%). The test is exact, not a tolerance, so the engine never calls final a source that has moved.

**The Conjura replay restates by construction.** `scripts/replay_conjura.py` copies the published values into every restated upload, so "unchanged" is true by how the replay is built. Whether a real Conjura-like source would show no growth in successive exports is not tested here. The engine's inference is only as good as the exports it is given.

## What changed

- `_delay.py::_final_platforms` decides finality per platform. `DelayForecast.run` returns an exact finding (point, low and high equal to what arrived) for cells of a final platform, with the step `delay.final`, the flag `final` in place of `immature`, and the stratum `age=Nd,final`. The stratum keeps final calls out of the calibration of calls that can still grow.
- `CampaignTotal` sums its days exactly when all of them are final, skips the same-direction miss correlation, and logs under `conversions,final` and `cost_per_conversion,final`.
- `_capability.py::restated_history` gives the single-upload text above when no date has been restated at all. When dates have been restated but too young or too few, the earlier text stays.
- `_explain.py` templates: `delay.final`, `total.final`, `total.final_cost`, `Flag.FINAL` and a headline "N conversions, final. No late conversions are expected."
- Versions: `delay_forecast` 2 to 3, `campaign_total` 1 to 2. Non-final answers are unchanged. The three golden files changed only in version labels and estimate id hashes (an id includes the version). Criteo and GA4 replays confirm it.
- `scripts/replay_ga4.py` read `delay_forecast@2` by name. It now reads the current key.

## Limits

- **The 30-day forecast stays unavailable on 7 days of restated data.** Zero growth by day 7 does not show zero growth by day 30, and the engine does not claim it.
- **A mixed warehouse is judged per platform.** One platform's final status never applies to another. The learned delay curve is still pooled across platforms, as before.
- **Segment ranking and change detection are not changed.** Both still flag a recent day `immature` by its age alone, and their matured-count adjustment reads a curve of 1 on final data, which is correct in number but says "recent days are still missing late conversions". That wording is open.
- **Calibration leaves a zero-width range a hair wide.** Once a stratum has 20 scored forecasts, the corrected high end sits about 1e-7 above the point. It is not exact to the last bit after calibration. Raw ranges are exact.
- **Not run.** GA360 (source not on this machine).

Evidence. Scratch runs under the session's scratchpad `ef-final`: Conjura 4 series x 45 days (each day once, and restated 7), Conjura 20 series x 120 days restated 7, Criteo 30 days and GA4 91 days, each before (a clean checkout of `3181f0f`) and after. Tests: `tests/test_final_numbers.py`.
