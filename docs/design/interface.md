# adperf interface: CLI and desktop app

The interface shows only what the engine can honestly answer. It is designed from the research findings in `docs/findings/`, not from a feature list. This document is the contract for the CLI, the Mac app and the HTML prototype.

## What the interface may claim

| The engine can say | So the interface leads with | It must not promise |
|---|---|---|
| Where each campaign's conversions will land once late ones arrive, with an honest 80% range | Campaign totals, early (7 days) and final (30 days) | Exact numbers for recent days |
| How earlier forecasts landed | A track record in plain sentences | Accuracy it has not measured |
| Within one campaign, which ad leads in a segment, on click rate or on cost per conversion | Segment answers, mostly "too close to call" | Per-segment winners on conversions, which are 85% too thin |
| What data is missing and what to upload next | A next step on every empty state | Blank cells, dashes or zeros standing in for "unknown" |

## Architecture

One local engine service owns the data. The CLI and the app are both clients of it.

```
  adperf CLI ─┐                       ┌─ reads: DuckDB cursors, never wait
              ├─ loopback HTTP ─ adperf serve ─┤
  Mac app ────┘   (contract v1)       └─ writes: one job queue, one writer
                       ▲
                       └─ events: JobChanged, LedgerChanged (CLI and app refresh together)
```

- **Why a service.** Starting Python and importing the engine takes 1.5 to 5.7 seconds on the development machine (measured, five runs). An app that started a process per click would stall on every click. A service pays that once.
- **One writer.** Only the service opens the ledger file. Writes go through one queue. Reads use cursors and never wait. DuckDB's file lock is the guard, so two services never race: the second `adperf serve` exits. The service is built and documented in [service.md](service.md) (loopback HTTP, bearer token, long-poll events). The CLI is a client of it: when a service answers, `run`, `brief`, `changes`, `track-record`, `capabilities`, `explain`, `recommend approve|reject` and `ingest upload` go through it and never import the engine. With no live service they run in process as before.
- **Bundling.** The Mac app carries a relocatable Python with the engine (an estimated 200 to 300 MB, not yet measured). It is signed, notarised and distributed outside the Mac App Store, so the CLI and the app share one data folder.

## The contract

Every interface renders from one typed JSON contract (`adperf ... --json`, and the service's routes).

- **Honest states are values, never nulls.** A number is `Estimated` (point, 80% range, what is seen so far), `Settled` (matured, no range), or `Unavailable` (a reason code, an engine-written sentence, and next steps). Each next step carries a button label and the CLI command that does it. The serialiser rejects nulls.
- **The engine writes the sentences.** Every claim carries a `say` string keyed by a code, written from the engine's `Verdict`. A client cannot overstate a result, and the strings can be translated later by code.
- **One id per number.** A campaign's final forecast shown on two screens is one `estimate_id`, so either opens the same explanation.
- **Versioned.** The contract has a version that `hello` returns, and a JSON Schema generated from the types.

The two runner packages (in the synthesis scratch folder) hold full type sketches. The base is runner A's `contract.py`. Its routes are `hello`, `home`, `campaigns/{id}`, `segments/{campaign}`, `why/{id}`, `recommendations`, `decision`, `track-record`, `readiness`, `uploads`, `uploads/preview`, `uploads/commit`, `jobs`, `events`, and `replay`. The service serves `hello`, `run`, `home`, `campaigns/{id}`, `segments/{campaign}`, `readiness`, `recommendations`, `changes`, `track-record`, `why`, `decision`, `uploads/preview`, `uploads/commit`, `jobs`, `events` and `shutdown`; `uploads` and `replay` are not served yet.

## CLI

Everyday commands sit at the top level. Research and public-dataset commands move under `adperf lab`.

| Command | Answers |
|---|---|
| `adperf` / `adperf overview` | Where will each campaign end up, and what needs me? |
| `adperf upload FILE [--known-at] [--dimension name=Header]` | Previews the mapping, asks once, writes, then answers. One step, not two. |
| `adperf campaign NAME` | How is this campaign landing, day by day? |
| `adperf segments CAMPAIGN [--metric ctr\|cpa\|cvr]` | Inside this campaign, which ad leads where? |
| `adperf why ID` | Why does it say that? (`--explain` on any command prints the same lines.) |
| `adperf recommendations`, `approve ID`, `reject ID` | What should I change, and what did I decide? |
| `adperf track-record` | Can I trust these ranges? |
| `adperf readiness` | What can I ask yet, and what should I upload for the rest? |
| `adperf uploads`, `service status\|stop\|logs`, `secret ...` | Housekeeping |
| `adperf lab fetch\|load\|build\|query\|analyze\|replay` | Research on public datasets |

Every command takes `--json`, `--as-of DAY` (time travel) and `--data-dir`. Long commands stream progress. `init` disappears: the service creates its data folder on first start.

## Desktop app

### One question per screen

| Screen | Question | Notes |
|---|---|---|
| Overview | Where will my campaigns end up, and what needs me? | Default screen. A table with so far, by day 7, final, and cost per conversion. At most two cards above it: waiting recommendations and the most useful next step. |
| Campaign | How is this campaign landing, day by day? | Pushed from an Overview row. A chart of daily ranges above the day table. |
| Segments | Inside this campaign, which ad leads where? | Campaign picker in the toolbar. "Too close to call" is styled as normal, because it is the common answer. |
| Recommendations | What should I change, and what did I decide? | Pending first. The two ranges on one axis, so the gap is visible. |
| Track Record | Can I trust these ranges? | "Of 212 forecasts like this, 81% landed in range (aim 80%)." |
| Data | What have I given it, and what would unlock more? | Uploads, quality issues, and each missing capability with its next step. |
| Inspector | Why does it say that? | Not a screen. It follows the selection and shows the explanation. |
| Upload (sheet) | Is this file read the way I meant? | Mapping preview, then the quality report, in one sheet. |

### Flows

1. **First run.** One sentence and one button, "Choose an export". Drop or pick a file. Confirm the mapping, where each field is a pop-up so a wrong guess is fixed in place. Read the quality report. Upload. The sheet closes at once and the toolbar shows progress. Day one honestly says "41 so far, too early to say", with one banner: "Upload 5 to 10 Nov again on or after 14 Nov", plus "Remind Me".
2. **Daily check.** Open the app, or drop today's export on the Dock icon. Numbers that changed roll to their new values. Nothing blanks out while the engine works.
3. **Why.** Click any number and the inspector explains it: the headline, the steps, the caveats, the track record, and the uploads it came from.
4. **Approve.** Approve or reject in the row or the inspector, with an optional note in a popover. The row moves to Decided. The decision can be changed later.
5. **Track record.** One row per kind of forecast, with an honesty label: about right, too wide, or too few to judge. A forecast not yet scored says when it will be.

### Track-record honesty label

Each track-record row carries a label with a code, so a client never decides it. The rule uses a 95% Wilson interval on the share of forecasts that landed in range, over the `n` forecasts scored.

1. The interval is wider than 20 percentage points: `too_few_to_judge`.
2. Otherwise, the interval contains the target (0.8 for an 80% range): `about_right`.
3. Otherwise, the whole interval is above the target: `too_wide`. The ranges catch more than they claim.
4. Otherwise, the whole interval is below the target: `too_narrow`. The ranges miss more than they claim.

Why Wilson and no fixed threshold. A cut-off on `n` or on the gap from 0.8 would be a number picked by hand, and nothing in the repository fixes it. The interval ties the label to what the sample can show. When coverage is near the target, the interval is 20 points wide at about 60 scored forecasts (computed: 21.8 points at 50, 19.9 at 60), so fewer than that never earn a verdict. Coverage nearer 0.5 needs more forecasts. The interval also stays inside 0 to 1, where a normal approximation would stray outside it. `engine.say.honesty` computes the label from this rule, and `adperf track-record --json` carries it on every row.

### Visual system

- **Liquid Glass on the navigation layer only**: sidebar, toolbar, sheet chrome, and one floating "recommendation waiting" control. Tables, range bars, charts and explanations sit on the plain window background, because small numbers need contrast that glass cannot guarantee. On macOS 26 the standard components supply the glass. The app paints none by hand except the one floating control.
- **Motion only where it means something.** A changed number rolls. A range bar moves to its new ends, and a narrower bar is the product's point. A decided recommendation moves to Decided. Time travel cross-fades. Nothing moves on scroll, hover or launch. With Reduce Motion on, all of it becomes a cross-fade.
- **Type.** SF Pro at the standard text styles, with tabular figures on every number.
- **Colour by role.** Label colour for answers, secondary for honest-state text (which must still pass contrast), and the accent for the forecast and the one primary action. Red and yellow are for blocking and warning quality issues only. No traffic-light colours on numbers, because a forecast is not good or bad.
- **Accessibility.** VoiceOver reads each range as one sentence, the engine's own. Reduce Transparency, Increase Contrast and Full Keyboard Access are all supported, and every action has a menu command and a shortcut.

### Prototype

A clickable HTML prototype of this design is in `docs/design/prototype/` (open `index.html` in a browser). Its numbers are made-up design data, and it predates the brief, change detection, campaign totals and the two horizons; see its README.

## Synthesis decision

Two runners designed full packages, each committed to a different architecture. Runner A (Fable) used a local engine service. Runner B (Sonnet) made the CLI's JSON output the only contract, with the app spawning `adperf` per request.

- **Base: runner A.** The deciding fact was measured. Python start-up plus engine import takes 1.5 to 5.7 seconds per process here, against runner B's guess of about one second. A spawn per request would stall the app. A service also gives one writer by construction, and pushes changes so the CLI and app refresh together.
- **Grafted from runner B:** the `say` strings keyed by code; a `Settled` state for matured numbers; the welcome-first first run; the "no traffic-light colours" rule; and the observation that the shell is thin enough to write twice, so a Windows shell later reuses the contract unchanged.
- **Both agreed, so kept as-is:** honest states as typed variants; one question per screen with the inspector for "why"; glass on navigation only; motion only where it carries meaning; research commands under `lab`.
- **Rejected:** runner B's `run` as a separate command (uploading now answers); runner A's `readiness` name was kept over B's `capabilities`, because "capability" also names a public-dataset tag.

## Decisions for the product owner

- The platform for the shipped app. The prototype comes first, in HTML. Native SwiftUI gives real Liquid Glass but needs a Mac to build. Tauri runs on Windows and Mac with imitated glass.
- The word for "final" (30 days).
- Whether the Segments screen ships in v1, given that most answers are "too close to call".
- The product name.

## Engine work this needs

1. `adperf serve` with the job queue, events, and lock-file start-up.
2. `--json` envelopes and the contract types, with `say` strings.
3. Upload preview without writing (the mapping and quality report as a dry run).
4. Answer cache keyed by what the ledger holds, so asking again is fast. Done: `engine.answer_*`, measured in `docs/findings/2026-12-answer-cache.md` (a repeat `run` 6.3 s to 59 ms in process). The first answer after an upload still recomputes.
5. Campaign totals and two default horizons (in progress).
