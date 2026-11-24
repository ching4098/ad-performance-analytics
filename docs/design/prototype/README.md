# adperf app prototype

`index.html` is a clickable prototype of the adperf Mac app, built from `docs/design/interface.md`. Open it in any browser; it has no external scripts. A private copy is published at https://claude.ai/artifact/48pVf32Aa8mGap9RzSYdb5 .

**Its numbers are made up.** They are design data for showing layouts and states, not results. Nothing analytical may be read from them. The engine's real results are in `docs/findings/`.

## What to try

The "Prototype" button at the bottom right, or the `\` key, switches between the first-run and daily-use scenarios and between light and dark.

1. **First run.** "Choose an Export…" opens the upload sheet. Upload stays disabled until the "Age" column is mapped. After upload, day one reads "41 so far, Too early to say", with a reminder to upload the same dates again.
2. **Daily use.** Upload today's export: numbers roll and range bars move to their new ends.
3. **Why.** Click any number and the inspector explains it. Arrow keys move through rows.
4. **Campaign.** Click a campaign row for its day-by-day ranges.
5. **Segments.** "Too close to call" is the normal answer; one segment has a leader.
6. **Recommendations.** Approve with a note; the row moves to Decided. Ctrl+Z undoes.
7. **Track Record.** Honesty labels per kind of forecast.
8. **Time travel.** The "As of" control or Alt+[ and Alt+].

## What it predates

It was built before the daily brief, change detection, campaign totals and the two forecast horizons existed. Those appear in the engine (`adperf brief`, `adperf changes`, `adperf run`) but not yet in the prototype. Glass and motion were checked in headless Chrome only, not in Safari, a screen reader or Windows high-contrast mode.
