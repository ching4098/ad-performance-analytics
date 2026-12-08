# adperf interface: terminal, script commands and desktop app

The interface shows only what the engine can honestly answer. It is designed from the research findings in `docs/findings/`, not from a feature list. This document is the contract for the terminal interface, the script commands, the desktop app (Windows and macOS) and the HTML prototype.

## What the interface may claim

| The engine can say | So the interface leads with | It must not promise |
|---|---|---|
| Where each campaign's conversions will land once late ones arrive, with an honest 80% range | Campaign totals, early (7 days) and final (30 days) | Exact numbers for recent days |
| How earlier forecasts landed | A track record in plain sentences | Accuracy it has not measured |
| Within one campaign, which ad leads in a segment, on click rate or on cost per conversion | Segment answers, mostly "too close to call" | Per-segment winners on conversions, which are 85% too thin |
| What data is missing and what to upload next | A next step on every empty state | Blank cells, dashes or zeros standing in for "unknown" |

## Architecture

One local engine service owns the data. The terminal interface, the script commands and the app are all clients of it.

```
  adperf cmds ─┐                      ┌─ reads: DuckDB cursors, never wait
              ├─ loopback HTTP ─ adperf serve ─┤
  Desktop app ┘   (contract v1)       └─ writes: one job queue, one writer
                       ▲
                       └─ events: JobChanged, LedgerChanged (all clients refresh together)
```

- **Why a service.** Starting Python and importing the engine takes 1.5 to 5.7 seconds on the development machine (measured, five runs). An app that started a process per click would stall on every click. A service pays that once.
- **One writer.** Only the service opens the ledger file. Writes go through one queue. Reads use cursors and never wait. DuckDB's file lock is the guard, so two services never race: the second `adperf serve` exits. The service is built and documented in [service.md](service.md) (loopback HTTP, bearer token, long-poll events). The script commands are clients of it: when a service answers, `run`, `brief`, `changes`, `track-record`, `capabilities`, `explain`, `recommend approve|reject|undo` and `ingest upload` go through it and never import the engine. With no live service they run in process as before.
- **Bundling.** The Tauri app carries a relocatable Python with the engine as a sidecar (an estimated 200 to 300 MB, not yet measured). On macOS it is signed, notarised and distributed outside the Mac App Store; on Windows it is code-signed. The script commands and the app share one data folder and one service.

## The contract

Every interface renders from one typed JSON contract (`adperf ... --json`, and the service's routes).

- **Honest states are values, never nulls.** A number is `Estimated` (point, 80% range, what is seen so far), `Settled` (matured, no range), or `Unavailable` (a reason code, an engine-written sentence, and next steps). Each next step carries a button label and the script command that does it. The serialiser rejects nulls.
- **The engine writes the sentences.** Every claim carries a `say` string keyed by a code, written from the engine's `Verdict`. A client cannot overstate a result, and the strings can be translated later by code.
- **One id per number.** A campaign's final forecast shown on two screens is one `estimate_id`, so either opens the same explanation.
- **Versioned.** The contract has a version that `hello` returns, and a JSON Schema generated from the types.

The two runner packages (in the synthesis scratch folder) hold full type sketches. The base is runner A's `contract.py`. Its routes are `hello`, `home`, `campaigns/{id}`, `segments/{campaign}`, `why/{id}`, `recommendations`, `decision`, `track-record`, `readiness`, `uploads`, `uploads/preview`, `uploads/commit`, `jobs`, `events`, and `replay`. The service serves `hello`, `run`, `home`, `campaigns/{id}`, `segments/{campaign}`, `readiness`, `recommendations`, `changes`, `track-record`, `why`, `decision`, `uploads/preview`, `uploads/commit`, `jobs`, `events` and `shutdown`; `uploads` and `replay` are not served yet.

## Script commands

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

The system diagram is `docs/design/architecture.html` (open it in a browser). It shows the app, the shell, the service, the ledger and the script commands, with routes, security and where each part is tested. Update it in the same pull request as a change to any of those.

### Platform decision

The desktop app is built with Tauri 2 (the current major version) and ships on Windows 11 and macOS. This settles the earlier "SwiftUI or Tauri" question: SwiftUI cannot ship on Windows, and the user wants both. The cost is that Tauri draws the interface in the system web view (WebView2 on Windows, WKWebView on macOS), so per-control Liquid Glass on in-page controls is not available and is imitated. Window-level Liquid Glass is real on macOS 26 and later: Tauri 2 has the window effects `liquidGlassRegular` and `liquidGlassClear`, which apply to the whole window, not to single controls. One interface codebase serves both. The per-OS differences below are skins and chrome, not separate designs.

Split of work. The web view draws screens from contract types. A thin Rust shell owns what a web page must not: finding or starting `adperf serve`, holding the bearer token, making the HTTP calls, native menus, notifications, window effects and drag-and-drop paths. The page never sees the token.

Checked against: the repository's own service docs, and the window effect names and OS requirements against the Tauri 2 configuration reference (v2.tauri.app/reference/config/, `windowEffects`). `titleBarStyle` and the web view origin on Windows are from memory and must be confirmed when the shell is built.

Window effect caveats. Effects need `transparent: true` on the window, with a transparent page background behind the sidebar (an opaque `body` hides the effect). Effects apply to the whole window, never to one popover. Mica and tabbed are Windows 11 only. Acrylic and blur perform poorly when resizing or dragging on some Windows builds. Linux has no window effects. An overlay title bar on macOS needs a drag region (`data-tauri-drag-region`) on the toolbar, dragging fails while the window is unfocused (Tauri issue 4316), and the title-bar height varies by OS version, so the toolbar must not hard-code it.

### One question per screen

| Screen | Question | Reads (served route -> contract type) | Status |
|---|---|---|---|
| Brief | What should I change, and how did the last advice go? | `recommendations` -> `BriefPayload{items, held_back, notes, follow_ups}`; writes `decision` -> `Rec` | Served. The list of rejected or older decisions is not served (engine work, small) |
| Overview | Where will my campaigns end up, and what needs me? | `home` -> `HomePayload{campaigns: CampaignRow{subject, figures}, total, waiting, unavailable}` | Served. A "By day 30" column needs `CampaignTotal` at horizon 30, which does not exist: engine work. v1 shows the 30-day forecast per day on the Campaign screen only |
| Changes | What moved since last week, and is it real? | `changes?since=` -> `ChangesPayload{window, before, summary, drivers, campaigns: shift/steady/too_early, unmet}` | Served |
| Campaign | How is this campaign landing, day by day? | `campaigns/{id}` -> `CampaignPayload{subject, figures, horizons: DaysGroup[], unavailable}` | Served. The 30-day group is `unavailable` until a re-upload 30 days on |
| Segments (tab of Campaign) | Inside this campaign, which ad leads where? | `segments/{campaign}` -> `SegmentsPayload{cuts: SegmentCut{ranked, lead: Clear{rec} or Unclear{too_close, thin, alone}}}` | Served. The metric filter is client side |
| Track Record | Can I trust these ranges? | `track-record` -> `TrackRecordPayload{by_made_at, by_size}` | Served |
| Data | What have I given it, and what would unlock more? | `readiness` -> `CapabilitiesPayload`; `uploads` -> `UploadsPayload{uploads: UploadRow{upload_id, file, platform, known_at, rows}}` | Served. Both the terminal interface and the desktop app draw the uploads list, newest first, with the file, when it was known, the platform and the row count |
| Inspector | Why does it say that? | `why/{estimate_id}` -> `ExplainPayload{headline, because, caveats, track_record, uploads}` | Served. Not a screen: it follows a clicked number |
| Upload (sheet) | Is this file read the way I meant? | `uploads/preview` -> `UploadPreview`; `uploads/commit` -> `Job` | Built. The shell holds the picked or dropped path under an opaque handle and sends the JSON `{path}` form. Only CSV is read (the service decodes text). The service takes breakdown overrides (`dimensions`) but no override for the other fields, so only breakdown columns are pop-ups and the rest are read-only |
| Progress (toolbar) | Is it still working? | `jobs`, `jobs/{id}` -> `Job{id, kind, state, say}`; `events` -> `JobChanged`, `LedgerChanged` | Served. `Job` has no progress fraction, so progress is a sentence and an indeterminate pulse: engine work if a bar is wanted |
| Startup (shell) | Is the engine ready? | `service.json`, `hello` -> `HelloPayload{contract, engine, service_id}` | Served |

Engine work this list names: (1) `CampaignTotal` at horizon 30, only if the product wants "By day 30" on Overview; (2) a route or field for older decisions, including rejected ones, and a way to undo a decision back to pending and list items decided today (undo and the decided list are done in contract 1.10.0: `decision` takes `pending`, and `BriefPayload.decided` holds the day's decided picks; older decisions are still not listed); (3) a way to retry a failed recompute (the service remembers a failure per question and ledger revision and does not queue the same job again until a write moves the revision, so a "Try again" button has nothing to call); (4) optional job progress. Nothing else in the prototype needs a new route.

Sidebar order: Brief, Overview, Changes (under Today); Track Record, Data (under Trust and data). Campaign is pushed from any campaign row, with Back. Which of Brief and Overview opens first is an open decision; the prototype has a switch for it.

### Flows

1. **Startup.** See the next section. The window opens at once with its chrome; the content area shows the startup state.
2. **First run.** One sentence and one button, "Choose an export". Drop or pick a file; the shell validates it and sends its path to `uploads/preview`. Read how each column was read and the quality report in the same sheet. A wrong breakdown column is fixed in place with a pop-up, and an unused column can be made a breakdown, which is how a blocked file is fixed; the other fields are read-only because the service has no override for them. A blocking issue disables Upload and a warning does not. The first-run welcome is built: every answer route answers an empty ledger with 200 and an `Empty` state whose `Reason` has the code `no_uploads`, and the app shows that reason's one sentence with one "Choose an export" button, keyed on the code and never on the wording. While an upload job runs on a still-empty ledger the welcome reads "Reading your export...". The sheet sends `platform: "auto"` and shows the platform the service detected as a pop-up from `UploadPreview.platform_choices`; changing it previews again. "Upload" calls `uploads/commit` and the sheet closes at once. Day one honestly says "41 so far, too early to say", with "Upload 5 to 10 Nov again on or after 14 Nov" and a reminder. A reminder is a local notification set by the shell, and is only delivered while the app is running (OS-scheduled delivery is a later question).
3. **Daily check.** Open the app. The first screen draws from the last answer at once. If the service answers 202 `stale`, the old numbers stay on screen and the toolbar shows "Updating answers", with the job's own sentence. On `LedgerChanged` the screens read again and changed numbers roll to their new values and range bars move to their new ends. On 202 `computing` (no answer yet) rows show placeholders and the job's sentence, never zeros. On 500 `failed` the screen shows the failure's `say` and, until engine work (4) lands, tells the person to upload again or restart.
4. **Brief and follow-up.** The Brief shows at most five pieces of advice a day (the cap is a placeholder), each with the gain range on an axis that includes zero, and Approve or Reject. Above them, "How earlier advice went" lists the follow-ups: whether the favoured segment did better, and what the move would have brought. Each follow-up says it assumes the person made the change, because the engine assumes an approved recommendation was carried out. Approving records a decision and changes nothing in an ad account. A decided item leaves the list and appears under "Decided today", which the service fills from `BriefPayload.decided` (the brief day's picks that have a verdict, newest first). Each has Undo, which sends `decision` with `verdict: "pending"`; the card says "Undoing..." until a fresh brief no longer lists it, and then the item is back on the list because the service says so, not because the app hid it. A decision changes the brief's cache key, so the brief read right after an undo is usually a 202 `stale` answer that still lists the old decisions; the card keeps waiting through it. Ctrl+Z or Cmd+Z undoes the latest decision of the session, or else the newest one listed. It does nothing while focus is in a text field, a dialog or the upload sheet, while a decision is still being recorded or an undo is still waiting for a fresh brief, or when something else already handled the key, so two presses never undo the same pick twice.
5. **Changes.** Opens with the window and the week before, a one-sentence summary (including how much is still to arrive), then "where it came from" (the drivers) and one row per campaign: Real shift, Steady (within normal variation), or Too early with the date to check. A real shift expands to its path (the day, the segment). The words never say "good" or "bad".
6. **Campaign.** A card with the by-day-7 total, its range, so far, and cost per conversion. Below, two horizon tabs, "Early (by day 7)" and the 30-day forecast (a placeholder name), then a chart of daily ranges and the day table. The early forecast is about 72% of the 30-day one for the same day on Criteo, so the tabs label both and never show them as one number. An unavailable horizon says what it needs and the earliest day to upload again. The day comes from the service as `Reason.reminders[].on` (contract 1.10.0), and the screen shows it as "Earliest day to upload again". There is no Remind-me button until it is decided who schedules and keeps a reminder (issue #42).
7. **Why.** Click any number and the inspector explains it: the headline, the steps, the caveats, the track record and the uploads it came from.
8. **Track record.** One row per kind of forecast, with a range bar for the share that landed in range, the aim line at 80%, and the engine's honesty label.

### Startup

The Rust shell does this on launch, in order. The window and its chrome show immediately.

1. Work out the state directory: `%LOCALAPPDATA%\adperf\<8 hex of sha1(ledger path)>\` on Windows, `~/Library/Application Support/adperf/<same>/` on macOS. Read `service.json` (`pid, port, token, service_id, engine, contract`).
2. If it exists, call `GET http://127.0.0.1:<port>/hello` from Rust with the `Host` header and `Authorization: Bearer <token>`. A good answer means the service is live (a script command may have started it). Check `contract`: the app supports major 1 and reads newer minors tolerantly.
3. If there is no file, or the probe fails the same way `adperf service status` calls stale (pid gone, port refused, not a `hello`), start the engine: spawn the bundled `adperf serve` as a sidecar with `service_origins` set (below), then poll for a new `service.json` and a good `hello`. Start-up is all or nothing: `serve` writes `service.json` last, so the file appearing means it is ready.
4. If the spawned process exits first, read its one `error:` line. A second service on the same ledger exits 1 with the pid and port of the first. If that service does not answer, the ledger is held by something else.
5. Then open the events long poll (`events?after=N&wait=25`) from Rust and relay `JobChanged` and `LedgerChanged` to the page. A cursor lower than the last one sent, or a changed `service_id`, means the service restarted: reset state and read again.

Which origin and token path. The page calls nothing directly. A browser or web view page cannot use the service: it must send the `Authorization` header, which needs a CORS preflight, and the service does not answer a preflight usefully: a real preflight carries no token, so the gate answers 401 or 403, and the 405 for `OPTIONS` comes only when the request is authenticated. So every request goes through Rust commands, and Rust sends no `Origin`, so none is checked. Still set `service_origins` when the shell spawns the service, as a defence in depth if an HTTP plugin that adds `Origin` is ever used: `tauri://localhost` (macOS) and `http://tauri.localhost` (Windows, the default web view origin in Tauri 2; `https://tauri.localhost` if the app turns on the HTTPS scheme). The token stays in Rust memory and is never written anywhere else. Re-read `service.json` once on a 401, because the token changes on every start.

What the user sees.

| State | Shown | Actions |
|---|---|---|
| Starting | "Starting adperf" with three steps: looking for the engine, starting it, opening your data. Nothing is drawn for the first 300 ms, to avoid a flash when the service is already live. | None |
| Data folder in use | "Your data is in use": another adperf holds the folder (the pid), is not answering. Plain words, then the `error:` line in a code box. | Show log, Try again |
| Engine missing or crashed | "The engine did not start. Your data is safe." and the exit code. | Copy details, Try again |
| Contract mismatch | "This version of adperf is out of date": the app was built for an older engine than `hello` reports. | Check for updates |
| Lost while running | A banner "Reconnecting" over the last answer, then the Starting steps again if the service is gone. The shell restarts it once. | Try again |

Ownership. The shell stops nothing on quit. The service exits by itself after 10 minutes with nothing to do, and an open `events` poll counts as activity, so it lives while the app is open. If a script command is using it, quitting the app does not cut it off. This is a recommendation, not decided.

Not verified here: how Tauri's sidecar packaging bundles a relocatable Python engine on each OS (size, signing, antivirus false positives on Windows), and the idle-exit and ledger-lock behaviour on macOS, which the service doc says was only run on Windows.

### Track-record honesty label

Each track-record row carries a label with a code, so a client never decides it. The rule uses a 95% Wilson interval on the share of forecasts that landed in range, over the `n` forecasts scored. The row carries that interval as `in_range.lo` and `in_range.hi` (contract 1.10.0), so the app and the terminal interface draw it from the payload and never compute it.

1. The interval is wider than 20 percentage points: `too_few_to_judge`.
2. Otherwise, the interval contains the target (0.8 for an 80% range): `about_right`.
3. Otherwise, the whole interval is above the target: `too_wide`. The ranges catch more than they claim.
4. Otherwise, the whole interval is below the target: `too_narrow`. The ranges miss more than they claim.

Why Wilson and no fixed threshold. A cut-off on `n` or on the gap from 0.8 would be a number picked by hand, and nothing in the repository fixes it. The interval ties the label to what the sample can show. When coverage is near the target, the interval is 20 points wide at about 60 scored forecasts (computed: 21.8 points at 50, 19.9 at 60), so fewer than that never earn a verdict. Coverage nearer 0.5 needs more forecasts. The interval also stays inside 0 to 1, where a normal approximation would stray outside it. `engine.say.honesty` computes the label from this rule, and `adperf track-record --json` carries it on every row.

### Visual system

Rules that stand on both OSs:

- **Glass or Mica on the navigation layer only**: sidebar, toolbar and sheet chrome. Tables, range bars, charts and explanations sit on the plain window background, because small numbers need contrast that translucency cannot guarantee.
- **No traffic-light colours on numbers.** A forecast is not good or bad. Red and amber are for blocking and warning quality issues only. A real shift is marked with an arrow and a word, not a colour.
- **Motion only where it means something.** A changed number rolls, a range bar moves to its new ends, a decided recommendation moves to Decided, and a window cross-fades when time travelling. Nothing moves on scroll, hover or launch.
- **Never colour alone.** A range bar is a grey "seen" bar, a range with solid edges, and a point tick. It stays readable in forced colours.
- **Colour by role.** Label colour for answers, secondary for honest-state text (it must still pass contrast), accent for the forecast and the one primary action.
- **Tabular figures** on every number.

How the two skins differ:

| Area | macOS | Windows 11 |
|---|---|---|
| Navigation material | Vibrancy (`sidebar` effect) behind a translucent sidebar. Vibrancy or, on macOS 26 and later, the window-level `liquidGlassRegular` effect (whole window, needs a transparent window). Per-control glass on in-page controls stays imitated: toolbar buttons and the one floating control are a capsule with a 1 px light edge, blur and a soft shadow, because the system draws glass only for native controls, which a web view does not get | Mica on the sidebar and title bar (`mica` effect), which tints from the wallpaper and does not blur what is behind it. Window effects apply to the whole window, so Acrylic cannot be a native surface for one popover. Flyouts, the jobs popover and the upload dialog get a CSS-imitated acrylic (tinted, blurred, opaque when Reduce transparency is on) over the Mica window. The content layer is a plain rounded panel. Windows 10 and machines without Mica get a solid tint |
| Title bar and window controls | Overlay title bar (`titleBarStyle` overlay, hidden title) with the native traffic lights inset over the sidebar; it needs `data-tauri-drag-region` on the toolbar, and dragging fails while unfocused (Tauri issue 4316). The toolbar is unified with the title area | Native title bar kept (not custom-drawn), so snap layouts, the system caption buttons and drag behaviour are correct. App icon and name on the left. Mica extends under it |
| Menus or command bar | Native menu bar: adperf, File, Edit, View, Go, Window, Help, built with the Tauri menu API. Every action is a menu command. Toolbar holds icon-only buttons with tooltips and one labelled primary, "Choose Export..." | No menu bar. A command bar in the page header: labelled commands "Refresh" and "Choose export", an overflow "..." menu for time travel, settings, about. Settings is a nav item at the bottom of the pane. Fluent sentence case, no ellipsis on commands that open a sheet |
| Navigation | Source-list sidebar, selection is an accent tint | NavigationView pane: 36 px rows, a 3 px accent pill at the left of the selected row. Recommendations waiting show as a badge on Brief; there is no floating control. An in-page InfoBar can carry the same message |
| Floating control | One floating "N recommendations waiting" capsule, shown when away from the Brief | None |
| Shortcuts | Cmd: Cmd+O choose export, Cmd+1 to Cmd+5 screens, Cmd+Z undo the latest decision on the Brief, Cmd+[ back, Cmd+, settings, Cmd+W close window, Cmd+Q quit | Ctrl: Ctrl+O, Ctrl+1 to Ctrl+5, Ctrl+Z (undo on the Brief), Alt+Left back, Ctrl+, settings, Alt+F4 close. Ctrl+K opens a command search on both |
| Fonts | SF Pro (`-apple-system`), text style sizes, SF Pro Display for titles | Segoe UI Variable (`"Segoe UI Variable Text"`, Display for titles), Segoe UI on Windows 10. Body 14 px, title 20 px |
| Corner radius | 10 to 14 px window and cards, capsule buttons | 8 px window, 4 px controls, 6 px cards |
| Tabular figures | `font-variant-numeric: tabular-nums`. SF Pro supports it | Same. Segoe UI Variable supports `tnum` too. Neither font is bundled: SF Pro cannot be redistributed, and the system font is what a native app uses |
| Focus ring | System-style 3 px accent ring outside the control | Fluent double ring: a 2 px dark inner and 1 px light outer line, visible on any background and in high contrast |
| High contrast | macOS Increase Contrast (`prefers-contrast: more`): opaque navigation, stronger separators, 1 px borders on cards. Differentiate Without Colour: the range bar edges and tick already carry the meaning | Contrast themes (`forced-colors: active`): system colour keywords for text, borders, selection (`Highlight`), links; range bars keep a 2 px `Highlight` outline and a filled tick; no reliance on fills; the accent button becomes `ButtonFace` with a border |
| Reduce transparency | The shell reads the system setting (`prefers-reduced-transparency` where the web view supports it, otherwise a native read) and turns off the window effect and every blur: opaque sidebar, toolbar and sheet | The shell reads Transparency effects (Settings, Accessibility, Visual effects) and turns Mica and Acrylic off: solid layer colours |
| Reduce motion | `prefers-reduced-motion`: a rolling number and a moving bar become a 300 ms cross-fade, the job pulse stops | Animation effects off maps to the same media query: same behaviour |
| Screen reader | VoiceOver reads each range as one sentence, the engine's own | Narrator and NVDA read the same sentence from the element's accessible name (`role=img` with `aria-label` on each bar). Full keyboard access on both: every row is focusable, Enter opens it |

Both are built into the prototype: use the OS toggle, the Light and Dark toggle, and the Reduce transparency, Reduce motion and High contrast switches. Window effects themselves (vibrancy, Mica) cannot be shown in a browser; the prototype fakes them with a translucent or tinted layer. What it does not test is listed in its README.

### Prototype

`docs/design/prototype/index.html` is a clickable prototype of this design. Open it in any browser; it has no external scripts. Its numbers are made-up design data. See its README.

## Synthesis decision

Two runners designed full packages, each committed to a different architecture. Runner A (Fable) used a local engine service. Runner B (Sonnet) made the script commands' JSON output the only contract, with the app spawning `adperf` per request.

- **Base: runner A.** The deciding fact was measured. Python start-up plus engine import takes 1.5 to 5.7 seconds per process here, against runner B's guess of about one second. A spawn per request would stall the app. A service also gives one writer by construction, and pushes changes so the script commands and app refresh together.
- **Grafted from runner B:** the `say` strings keyed by code; a `Settled` state for matured numbers; the welcome-first first run; the "no traffic-light colours" rule; and the observation that the shell is thin enough to write twice, so a Windows shell later reuses the contract unchanged.
- **Both agreed, so kept as-is:** honest states as typed variants; one question per screen with the inspector for "why"; glass on navigation only; motion only where it carries meaning; research commands under `lab`.
- **Rejected:** runner B's `run` as a separate command (uploading now answers); runner A's `readiness` name was kept over B's `capabilities`, because "capability" also names a public-dataset tag.

## Decisions for the product owner

The platform is decided: Tauri 2 on Windows and macOS (see Desktop app). These stay open, each with a recommendation and the reasoning. The owner decides.

- **The word for "final" (30 days).** Recommendation: "30-day forecast" in sentences and "By day 30" in headers, and do not use "final". Reasoning: the number is still a forecast with a range, and the early number is 71% to 73% of it on Criteo, so the two labels must differ and say what they are. "Final" promises a number that will not move, and "Settled" is already the contract's name for a matured number. The one function `horizon_name` makes a later change cheap.
- **Segments in v1.** Recommendation: ship it, but as a tab inside Campaign, not a sidebar screen. Reasoning: 85% of segment answers are too thin on conversions and most click-rate answers are "too close to call", so a top-level screen would mostly say "nothing". The evidence still matters: the Brief's advice comes from these rankings, so the tab is where a person checks one. The route `segments/{campaign}` is served either way.
- **Whether the Brief replaces Overview as the first screen.** Recommendation: keep Overview first for v1, with the waiting advice as a card on top and a badge on Brief. Reasoning: campaign totals are the claim backed by two datasets (6.0% against 18.6% error on Criteo, 7.7% against 13.7% on GA4). The brief's top-five precision was shown on Criteo only, GA4 could not test the cap, and the cap of five is a placeholder. Revisit once a second dataset supports the cap, or if people say the daily ritual is the brief. The prototype can start on either.
- **The name.** Recommendation: keep "adperf" as the working name through the first beta, and choose before the first signed installer. Reasoning: nothing in the evidence favours a name. But the name becomes the bundle identifier, the code-signing identity, the per-user data folder and the store listing, which are costly to change after users have data. Check it for trademark conflicts before signing.

## Engine work this needs

1. `adperf serve` with the job queue, events, and lock-file start-up.
2. `--json` envelopes and the contract types, with `say` strings.
3. Upload preview without writing (the mapping and quality report as a dry run).
4. Answer cache keyed by what the ledger holds, so asking again is fast. Done: `engine.answer_*`, measured in `docs/findings/2026-12-answer-cache.md` (a repeat `run` 6.3 s to 59 ms in process). The first answer after an upload still recomputes.
5. Campaign totals and two default horizons. Done: `CampaignTotal` at horizon 7 and both delay horizons run by default (`docs/findings/2026-11-campaign-totals.md`, `2026-11-two-horizons.md`).
6. For the desktop app, from the Desktop app screen table: `CampaignTotal` at horizon 30 (only for a "By day 30" Overview column), older and rejected decisions, a way to retry a failed recompute, and optional job progress.
