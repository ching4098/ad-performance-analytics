# Change detection for the weekly review

Status: pass rule fixed, not yet run.

## Pass rule (fixed before the first run)

All ground truth comes from the real Criteo and GA4 replays. No value is injected, scaled or synthesised. (The brief asked for injected shifts; the product owner overruled that before any were made.)

Definitions:

- A **window** is 7 consecutive days. Weeks are aligned to the replay's day 0. A comparison is window W against window W-1 for one campaign (GA4: one channel).
- **Matured** means every day of both windows is at least 7 days old, so each day is read as "conversions by day 7", the engine's early horizon. The matured comparison is made as of W's last day + 7.
- **Persists**: the change from W-1 to W persists when the matured W+1 lies on W's side of the geometric midpoint of W-1 and W.
- **Traffic-confirmed shift**: the campaign's clicks moved by 25% or more between W-1 and W. Clicks arrive without delay and in counts large enough that this is not noise, so conversions are expected to move with them. Size bands are the previous window's matured conversions: 10 to 29, 30 to 99, 100 to 299, 300 and more.
- **Placebo**: the same two calendar weeks, with the 14 days split into alternate days, so each half holds every weekday once. The values are real and only regrouped; any difference between the halves is noise.

A detector passes when it meets P1 to P4 on Criteo. GA4 is judged against the same lines where a line has at least 30 comparisons, and reported otherwise.

| | Line | Pass |
|---|---|---|
| P1 | False alarms: flag rate on placebo pairs (campaigns with 30+ conversions in the pair) | at most 10% |
| P2 | Precision: share of matured flags (max of the two windows 10+ conversions) that persist into W+1 | at least 75% |
| P3 | Detection: traffic-confirmed shifts of 25%+ with 100+ matured conversions in W-1, flagged in the clicks' direction once matured | at least 50% |
| P4 | Maturity: claims made 0 to 6 days after W's end that are not "too early", agreeing with the matured verdict (up, down, steady) | at least 90% |
| P5 | Attribution (judges the decomposition): for flagged shifts with a segment cut, the named main segment is (a) the one named once matured, for claims made early; (b) a segment whose own change persists into W+1 | (a) at least 80%; (b) at least 70% |

Also reported, not judged: P3 by shift size (25 to 50%, 50%+), by size band and by maturity (0 to 7 days after W's end); the "seen so far" comparison beside P4; the flag rate on all real comparisons; the raw largest-change segment beside P5.

Choice: the detector that passes P1 to P4. If both pass, the higher P3. If neither passes, the closer one ships with its failures stated.
