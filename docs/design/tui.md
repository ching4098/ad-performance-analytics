# adperf terminal interface

`adperf` with no arguments opens a full-screen terminal interface. It is the human interface to adperf, next to the desktop app. The subcommands that exist today (`adperf run --json`, `adperf brief`, `adperf ingest upload`, the research commands) stay as the **script commands**. CI, the Docker smoke test, the tests and the research work call them, and they print the same text and JSON as before. This page is the design and the spike result. Nothing in it is built.

Status: design, with two throwaway spikes (Rust and Python) that rendered the Overview from a real `home` answer. Numbers in this page are measured on the development machine (Windows 11, Python 3.12.7, Rust 1.100.1) unless marked inferred.

## Decisions in this page

1. The terminal interface is a client of the service, like the desktop app. Numbers still come from the Python engine. See [Stack decision](#stack-decision).
2. Every script command stays. Each is mapped below with the reason.
3. The screens are the desktop app's screens, over the same routes and contract types. Nothing new is invented that the contract cannot say.
4. The recommended stack is Rust with ratatui, sharing the desktop shell's client code. The Python alternative (Textual) is spiked and kept as the fallback.

## Command map

Source: `src/adperf/cli.py` on main at 3b4abff. "Script" means the command stays as it is and is what a program calls. "Screen" and "action" mean the terminal interface also does it for a person. Nothing is deleted.

| Today | In the terminal interface | Stays as script command | Why |
|---|---|---|---|
| `adperf` (no args, prints help) | Opens the interface when stdin and stdout are terminals. With no terminal it prints help as today | Yes, help text | A pipe or CI job that runs bare `adperf` must not hang waiting on a screen |
| `run [--as-of] [--show] [--json]` | Overview screen (reads `home`) and the Refresh action | Yes | `run --json` is the contract's full answer. CI, the smoke test and the tests use it |
| `brief [--as-of] [--limit] [--json]` | Brief screen (`recommendations`) | Yes | Scripts read the day's advice |
| `changes [--since] [--as-of] [--show] [--json]` | Changes screen | Yes | Same |
| `track-record [--as-of] [--json]` | Record screen | Yes | Same |
| `capabilities [--as-of] [--json]` (named `readiness` in the route and design) | Data screen | Yes | Same |
| `explain ID [--json]` | Inspector (`why/{id}`), opened with `w` on any number | Yes | A script or a pasted id from a log needs it |
| `recommend approve ID`, `recommend reject ID` | Actions `a` and `x` on the Brief | Yes | Automation and tests record decisions without a screen |
| `ingest upload FILE [--platform] [--known-at] [--dimension] [--mapping] [--yes] [--json]` | Upload flow (preview, approve, reject) | Yes | `--yes` and `--json` are the unattended path the tests and CI use. `--mapping` has no service route, so the flow offers it only through the script command |
| `serve` | Started by the interface when no service answers | Yes, script only | It is a process, not a screen |
| `service status`, `service stop` | Status shown in the footer. "Stop service" in the command palette | Yes | Scripts and the app shell use them |
| `version [--json]` | Version line in the Help screen and the footer | Yes | Scripts read the engine and contract versions |
| `init` | First run creates the data folder (the service already does) | Yes, until the design's "init disappears" lands | Removing it is a separate change |
| `secret set\|status\|delete` | Not in v1. A later Settings screen can show `status` and take a masked entry for `set` | Yes | It needs masked input and a keyring check. Scripts and the doctor flow use it today |
| `sources list`, `fetch`, `load`, `build`, `query`, `analyze ctr\|uplift` | None | Yes. They move under `adperf lab` as `interface.md` already plans | Research on public datasets. They are long batch jobs with no per-campaign answer to draw |

New, design only. These are in `interface.md`'s table but not on main yet:

| Name | Terminal interface | Script command |
|---|---|---|
| `overview`, `campaign NAME`, `segments CAMPAIGN`, `why ID`, `recommendations` | The same screens | Added later under the names in `interface.md`. The interface needs none of them to exist |
| `uploads` (list) | Data screen table | The route `uploads` is not served yet (engine work 2 in `interface.md`) |
| `adperf tui [--as-of DAY] [--screen NAME] [--data-dir DIR]` | Opens a screen directly, for example `--screen campaign:10341182` | Not a script command. It is the explicit spelling of bare `adperf`, for shortcuts and docs |

The rule behind the table: a command stays a script command when a program, not a person, is its caller. Every one of them has such a caller today (CI, tests, the Docker smoke test, research scripts), which is why none is deleted.

## Screens

One question per screen, as in `interface.md`. Each screen is the app's screen: same route, same contract type. The text below is the target at 80 by 24. Only the Overview was rendered by the spike (from the real replay ledger); the rest are drawn by hand. Numbers on hand-drawn screens are illustrative.

Frame, on every screen: a tab row on top, the content, a status line, a key hints line.

```
 [1 Overview]  2 Brief (3)  3 Changes  4 Record  5 Data            ? help  q quit
```

The count on Brief is `HomePayload.waiting`. At 120 columns or wider the tab row becomes a left sidebar, as the app's sidebar. The status line holds, from left: service state, as-of day, active job sentence. The hints line shows the keys of the focused screen only (htop's bottom bar).

### Overview (`home` -> `HomePayload`)

Question: where will my campaigns end up, and what needs me? This is the spike's real output at 120 columns (text rendered by Textual, the Rust spike's `TestBackend` buffer is the same table):

```
 adperf  Overview: where will my campaigns end up, and what needs me?
 Campaign    So far   Once late conversions arrive (80% range)  Conv.  Cost/conv.
 10341182     2,801   ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒     ├─●─┤                4,302       0.01
 32368244     3,101   ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒├●─┤                    3,637       0.01
 9100693      3,181   ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒├●┤                      3,330       0.00
 15184511     2,537   ▒▒▒▒▒▒▒▒▒▒▒▒▒▒├─●─┤                      3,160       0.01
 16184517     1,584   ▒▒▒▒▒▒▒▒●┤                               1,692       0.00
 Local | as of 2026-01-31 | 30 of 669 campaigns | 269 recommendations waiting
```

The range bar reads: `▒` what has been seen so far, `├─┤` the 80% range, `●` the best estimate. The edges and the tick carry the meaning, never the colour. One bar is 28 cells at 120 columns and 20 at 80 columns. Enter opens the Campaign. `w` on a row opens the Inspector for that row's conversions estimate (the `estimate_id` on the figure). A "Waiting on you" line shows `waiting` and `b` jumps to the Brief. A `Missing` block lists `unavailable` groups, each with its engine-written reasons.

### Answer states

Every answer route can return one of six things. The screen draws the state, never a null and never a zero. The same rule as the app's `useAnswer`.

| State | Route result | What the screen shows |
|---|---|---|
| fresh | 200, the payload | The screen |
| stale | 202, `StaleAnswer{job, answer}` | The old answer, with a banner. Rows stay |
| computing | 202, `Computing{job}` | A placeholder table and the job's sentence |
| failed | 500, `Failed{job, say}` | The failure's `say`, and what to do |
| refused | 4xx, 5xx `Say` with code `service.*` | The refusal's sentence |
| empty | 200, `Empty{reason}` (contract 1.8.0, `no_uploads`) | The reason's sentence and its next step as an action |

```
 Stale. Rows stay, the status line says why.
 ┌──────────────────────────────────────────────────────────────────────────┐
 │ These numbers are from an earlier upload. Updating answers: recomputing  │
 │ the forecasts for your latest upload.                                    │
 └──────────────────────────────────────────────────────────────────────────┘
 Campaign    So far   Once late conversions arrive (80% range)  Conv.
 10341182     2,801   ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒     ├─●─┤                4,302   (rows as before)
 ...
 service 127.0.0.1:54060 | as of 2026-01-31 | ⠙ Updating answers (11 s)
```

```
 Computing. No answer exists yet. No zeros.
 Where will my campaigns end up, and what needs me?

   Working on it
   Forecasting every campaign for the first time. This takes a few seconds.

   ⠹ 4 s                                                 Esc: keep waiting
 service 127.0.0.1:54060 | as of 2026-01-31 | ⠹ Forecasting
```

```
 Failed. 500. The service remembers the failure per question and ledger revision.
 Something went wrong forecasting your campaigns.
   <Failed.say.text, written by the engine>
 Until engine work 4 (retry a failed recompute) lands: upload again, or
 restart the service.                         [s] Restart service   [c] Copy details
```

```
 Refused. For example 404 no_such_campaign, 409 for a blocked upload.
 This campaign is not in your data.
   <Say.text for service.no_such_campaign>                          Esc: back
```

```
 Empty. Contract 1.8.0, `Empty{state:"empty", reason}` on every answer route.
 Nothing uploaded yet
   No campaigns have been logged, so there is nothing to forecast.
   <Reason.say.text>

   Next step                                           [u] Choose an export
```

The reason's `next_steps` carry a `label` and a `command` string (today, a script command line). The interface shows the label as the action and the `u` key (upload) for the `no_uploads` case, and never prints the command line to a person. An engine-written `command` that has no key stays visible as plain text to copy. A follow-up (below, open questions) asks the engine to add an action code beside `command`.

### Inspector, "why" (`why/{estimate_id}` -> `ExplainPayload`)

It is not a screen. It opens as a side panel at 100 columns or wider and as a full-screen sheet below, on `w` over any number (an Overview figure, a day on the Campaign, a ranked claim, a change). Esc closes it. This is the spike's real inspector text, wrapped:

```
 Why does it say that?
 9100693, 25 Jan to 31 Jan: about 3,330 conversions by day 7 (early forecast;
 80% range 3,181 to 3,635). 3,181 so far.

 Because
   1. 7 recent day(s) are still missing late conversions. 3,181 have arrived
      so far, and the forecasts of those days add up to 3,329.8 by day 7.
   2. This campaign's days tend to miss in the same direction (correlation
      0.26, learned from its matured days), so the range is wider than the
      3,181 to 3,525 it would be if each day missed on its own.

 Caveats
   - Recent days are still missing late conversions.
   - No earlier forecast of this kind has been scored yet.

 Track record: none yet.   Uploads: 2 files          y copy id   Esc close
```

`y` copies the `estimate_id` (an OSC 52 write; see [Terminal support](#terminal-support)). `ExplainPayload.track_record` is `NoRecord` or `Calibrated{say, calibration}`; the panel prints the `say`.

### Campaign (`campaigns/{id}`, `segments/{campaign}`)

```
 10341182  How is this campaign landing, day by day?      [Early (by day 7)] 30-day
 By day 7: 4,302 (80% range 3,910 to 4,735)   So far 2,801   Cost/conv. 0.01
 Day      So far   Range
 31 Jan    412     ▒▒▒▒▒├─●─┤
 30 Jan    498     ▒▒▒▒▒▒├●┤
 29 Jan    530     ▒▒▒▒▒▒●
 ...
 30-day forecast: unavailable. It needs the same dates uploaded again 30 or
 more days after delivery.                              [r] Remind me
 Tab: Days | Segments            Esc back   w why   t time travel
```

The two horizon tabs (`h`, `l` or `[` and `]`) label both horizons and never show them as one number. The Segments tab shows each `SegmentCut`: ranked claims, and a lead of `Clear{rec}` (with `a` and `x` available, as on the Brief) or `Unclear{why: too_close|thin|alone, say}`. The metric filter (`ctr`, `cpa`, `cvr`) is client side, key `m`. "Remind me" is a local notification in the app; the terminal interface has no resident process, so it offers "Copy the date" instead. An unavailable horizon says what it needs and when it can first run.

### Brief (`recommendations` -> `BriefPayload`; writes `decision` -> `Rec`)

```
 What should I change, and how did the last advice go?
 How earlier advice went
   r-4fe5  The favoured segment did better. Assumes you made the change.
 Today (3 of 5 shown, 264 held back)
 > 1  For 10002432 favour x_cat6 other over x_cat6 29196072 (click rate 47.80%
      vs 42.60%)   gain  -2% ──┤▒▒▒●▒▒├── +9%      confidence 0.81
   2  For 10013589 favour x_cat6 28928366 over x_cat6 other ...
   3  ...
 a Approve   x Reject   Enter open campaign   w why
```

`a` and `x` ask once, in the status line: "Approve r-4fe5? y/n". Approving records a decision and changes nothing in an ad account, and the service cannot undo it today, so the question names that. The decision goes out as `decision` with `{id, verdict}`; a 200 returns the `Rec`, a 202 returns a job, shown in the job line. Undo stays unbound until engine work 3 lands, as in the app.

### Changes (`changes` -> `ChangesPayload`)

```
 What moved since last week, and is it real?
 25 Jan to 31 Jan against 18 Jan to 24 Jan.
 Total 41,220 against 39,870. 1,940 still to arrive.
 Where it came from: 10341182 +61%, 32368244 -22%
 Real shift  10341182   Steady  9100693   Too early  15184511 (check on 3 Feb)
 Enter on a real shift shows its path: the day, the segment.
```

The summary and each path line are the engine's `Say`. No row uses "good" or "bad".

### Record (`track-record` -> `TrackRecordPayload`)

```
 Can I trust these ranges?
 Kind                 n    Landed in range              Label
 Early, by day 7     64    ▒▒▒▒▒▒▒▒├──●─┤▒▒|80%          About right
 By size: large      22    ▒▒▒▒├──●──┤  |80%             Too few to judge
```

One row per kind, a range bar with the aim line at 80%, and the engine's honesty label (`HonestyCode`). With `NothingScored`, the row is the `say`.

### Data (`readiness` -> `CapabilitiesPayload`, `uploads`)

```
 What have I given it, and what would unlock more?
 What you can ask             Needs
 Campaign totals, day 7       ready
 Segment ranking, conv. rate  Upload a breakdown with conversions.
 30-day forecast              Upload the same dates again on or after 3 Mar.
 Uploads (route not served yet)                                  u upload a file
```

Each unmet row is one row with all its `reasons` inside, as the contract's rule says.

### Upload flow (`uploads/preview`, `uploads/commit`; contract 1.8.0)

Opens on `u` from anywhere, or from the `no_uploads` Empty state. Three steps in one sheet. The flow targets the contract `app-upload` adds: `UploadPreview.platform_detected` and `platform_choices: list[PlatformChoice{key, name}]`, and the `no_uploads` Empty state. If that branch has not merged, step 2 omits the platform pick and sends `platform` as `generic`.

```
 1  Choose a file
 File path (drop a file on the terminal, or type; Tab completes):
 > C:\Users\ching\Downloads\ga4_export.csv
 Enter preview   Esc cancel
```

A file dragged onto most terminals types its path, so no special drop support is needed. The path is sent as the JSON `{path}` form, as the shell does.

```
 2  Is this file read the way I meant?          ga4_export.csv, 1,204 rows
 Platform   Google Analytics 4 (detected)     [p] change: Meta, TikTok, generic
 Taken on   2026-02-12                        [d] change
 Days       2026-01-06 to 2026-02-11
 Matched    campaign=Campaign  date=Date  clicks=Clicks  conversions=Key events
 Ignored    Session source, Device category
 Quality    warn: 3 rows without a date are skipped
 [Enter] Upload   [Esc] Reject   [m] Edit a mapping (script command only)
```

A blocked preview (`blocked: true`) shows its `block` issues in red words ("blocked") and offers only Reject and Copy details. It cannot be committed. A file already loaded (`already_loaded`) says so and offers "Open overview" in place of Upload. "Approve" is Enter and "reject" is Esc, to match the Brief's wording of a decision.

```
 3  Uploading
 ⠹ Writing 1,204 rows            job j-31 running      Esc: keep working
 (then) Done: 1,204 rows written. Day one honestly says 41 so far, too early
 to say. Upload 5 to 10 Nov again on or after 14 Nov.            Enter overview
```

The commit is a 202 and a `Job`. The sheet closes on the job's `done` and the screens read again on `LedgerChanged`.

### Time travel, as-of (`as_of` on every read route)

`t` asks for a day. The whole interface reads as of that day, the tab row turns into a labelled state, and every route call carries `as_of`.

```
 [1 Overview]  2 Brief  3 Changes  4 Record  5 Data
 ▌ Time travel: answers as of 2026-01-20, not today.        t change   T today ▐
 As of day (YYYY-MM-DD): 2026-01-20_                  Enter go   Esc cancel
```

Each distinct `as_of` is its own cached question and costs a recompute the first time (`service.md`), so the first read of a new day shows the Computing state. Decisions made while time travelling are not allowed: `a` and `x` are disabled with the sentence "Decisions are recorded for today only."

### Job progress

`Job{id, kind, state, say}` has no fraction (`interface.md`, engine work 5), so progress is a sentence and a spinner. The status line shows the oldest running job. `J` opens the list from `jobs`.

```
 Jobs                                                          Esc close
   j-31  commit_upload  running  Writing 1,204 rows
   j-30  recompute      done     Forecasts updated
   j-29  decide         done     Recorded
```

Events: the interface holds one `events?after=N&wait=25` long poll on its own thread. `JobChanged` updates the line; `LedgerChanged` makes the open screen read again. A cursor lower than the last one, or a changed `service_id`, means the service restarted: reset and read again, as the shell does (`interface.md`, Startup step 5).

### Startup

The first frame draws before anything slow. See [Startup](#startup-1).

## Keys

The interface is keyboard first. The mouse works for selection and scrolling and is never required. One keymap table is the single source of the bindings, the Help screen and the hints line, so they cannot disagree.

| Keys | Does | Convention followed |
|---|---|---|
| `j` `k` or arrows | Move down, up | lazygit, k9s, htop and vim |
| `g` `G` | First, last row | k9s and less |
| `h` `l` or `Tab` `Shift+Tab` | Move between panes and tabs | lazygit panels |
| `1` to `5` | Go to Overview, Brief, Changes, Record, Data | lazygit panel numbers. The app uses Ctrl or Cmd plus the digit; the terminal cannot rely on those |
| `Enter` | Open the row (a campaign, a change) | All three |
| `Esc`, `Backspace` | Back, close the panel | k9s and lazygit |
| `w` | Why: open the Inspector | New. Mnemonic |
| `a`, `x` | Approve, reject the selected advice, after a y/n | lazygit single-letter verbs on the selected item, with its confirmation |
| `u` | Upload a file | New. Mnemonic |
| `t`, `T` | Time travel to a day, back to today | New |
| `r` | Refresh now | lazygit |
| `J` | Jobs list | New |
| `/` | Filter the table | htop, k9s, lazygit, less |
| `:` or `Ctrl+P` | Command palette | k9s `:`. `Ctrl+P` is the editor habit and the Textual default |
| `?` or `F1` | Help for this screen | lazygit and k9s `?`. htop `F1` |
| `q` | Back out of a panel; on a top-level screen, quit | lazygit and htop. `Ctrl+C` always quits |
| `y` | Copy the selected id | vim yank, k9s |

The command palette lists every action by name, with its key and its script-command equivalent, so a person learns the script that does the same thing ("Approve recommendation (script: `adperf recommend approve ID`)"). It filters as you type. Entries: go to a screen, open a campaign by name, upload, time travel, refresh, copy id, show jobs, show service status, stop service, help, quit. A bad day or a refused action shows the refusal's sentence in the status line.

No binding uses Alt or Ctrl plus a digit. Terminal.app and some SSH clients swallow them.

## Startup

What the Rust interface does, in the order of the shell's `startup.rs` and `interface.md`:

1. Draw the frame and "Starting adperf" at once. The Rust spike drew it 20 ms after spawn.
2. Read `service.json` from the state directory (the shell's `state::locate`, which honours `ADPERF_LEDGER_PATH`, `ADPERF_DATA_DIR` and `ADPERF_SERVICE_DIR`). Probe `hello`. A good answer with contract major 1 means a service is running (the app or a script command may have started it). The status line says `service 127.0.0.1:<port>`.
3. If there is none, start `adperf serve` (the shell's `ServeProcess` and `startup::run`), with steps shown as "looking for the engine", "starting it", "opening your data". Nothing is drawn as a step for the first 300 ms, to avoid a flash when the service is already live.
4. Failures reuse the shell's `Failure` values and the same wording: data folder in use (pid, `error:` line), engine missing or crashed (exit code, "Your data is safe"), contract mismatch ("This version of adperf is out of date"), timed out after 45 s. Each has Copy details and Try again.
5. Open the `events` poll and read the first screen.

A service on another machine is not supported, and the design does not pretend otherwise. `service.json` names a loopback port and a token in a per-user state directory, and the service rejects any `Host` other than `127.0.0.1:<port>`. Running adperf on a remote host over SSH works, because the interface and the service are then on the same machine. A service in a container works with `docker exec -it` into the container. An SSH port forward of the same local port would present the right `Host`, but that is inferred and not tried. A second user's service is never reached: the state directory is per user.

Two things differ by stack. The Rust interface has no in-process mode: it cannot run the engine, so with no service it starts one. The Python interface (the alternative) can call `backend.choose()` and fall back to `Local`, which runs the engine in the same process. That is why the Textual spike has a Local row in the numbers below and the Rust spike has a "service must start" row. A start leaves the service running; it exits by itself after 10 minutes with nothing to do (`service.md`), and quitting the interface stops nothing, the same rule the shell uses.

## Terminal support

A terminal interface offers less than the desktop app in several places. It says so here.

| Terminal | Works | Limits |
|---|---|---|
| Windows Terminal | Full colour, Unicode box and block characters, mouse, resize. The target on Windows 11 | Not verified live in this unit. Both spikes were checked headless only (the Rust `TestBackend`, Textual's pilot). Before release, run both spike binaries by hand in Windows Terminal |
| Old console host (`cmd.exe` window, Windows 10) | Runs, with the Windows console API | Fewer glyphs by font. Recommend Windows Terminal. Treat as best effort |
| macOS Terminal.app | 256 colours, mouse, resize | No true colour, so the palette is chosen to survive 256. No Alt bindings, because Option is not Meta by default |
| iTerm2 | True colour, mouse, OSC 52 copy | OSC 52 needs a setting turned on, so `y` says "copied" only when the terminal confirms nothing, and also prints the id |
| Linux terminals (gnome-terminal, kitty, alacritty, xterm) | Full | The Linux virtual console has 16 colours and a small glyph set: it gets the ASCII range bar below |
| SSH, tmux | Works. Redraws send changed cells only | `COLORTERM` is not forwarded by default, so true colour may fall back to 256. tmux needs `tmux-256color` and a true colour override. OSC 52 passes through tmux only when allowed |

ASCII fallback. When `LANG` is not UTF-8 or `TERM=linux`, or `ADPERF_ASCII=1`, the range bar uses `.` for seen, `[---]` for the range and `*` for the estimate. The ASCII bar carries the same three parts.

No colour. The interface reads `NO_COLOR` (set to any value turns colour off; Textual's own code checks it, and the Rust interface checks it before building styles). Meaning never rides on colour, so nothing is lost but emphasis: the range bar is `▒ ├─●─┤`, a real shift is the arrow and the word, blocked is the word, the cursor row is reverse video, which stays with no colour. The visual-system rule "no traffic-light colours on numbers" holds.

Narrow widths. The minimum is 80 by 24. Three tiers:

| Width | Layout |
|---|---|
| 120 or more | Sidebar, table, inspector side by side |
| 100 to 119 | Tab row, table, inspector side by side |
| 80 to 99 | Tab row and one pane. The inspector is a full-screen sheet. The bar is 20 cells, and "Cost/conv." is dropped before the bar is narrowed |
| under 80 or 24 | One sentence: "Make this window at least 80 by 24." No broken layout |

The Textual spike at 80 by 24 showed the failure: the inspector took a third of the width and the bar column header was cut. The design hides the inspector by default at 80.

Screen readers. A terminal interface is a weak fit, and the desktop app is better for a screen reader user. A terminal screen reader (NVDA with Windows Terminal, VoiceOver with Terminal.app) reads the character grid. It has no table or focus structure to follow, and it announces redraws. Neither ratatui nor Textual exposes an accessibility tree (Textual's is inferred from its docs and not checked here; ratatui draws a cell buffer). What the design does offer:

- Every claim is the engine's own sentence, so reading a row line by line is meaningful.
- A plain mode, `adperf --plain` (or `NO_COLOR` with `TERM=dumb`, or a non-terminal), skips the full screen and prints the script commands' text. That text is already sentence-based and linear. It is the accessible path, and it already exists.
- The status line is the one place that changes, so a reader can watch one line.

## Stack decision

The user's rule is that anything about adperf as a program goes in Rust, and anything that produces a number stays in Python. The terminal interface is the first kind. It draws what the service answers. It computes no number. That makes it a Rust program talking to the Python service, which is also what the desktop shell already is. The Python option is spiked so the choice rests on measurement and not on a default.

Both spikes render the Overview from a real `home` answer on a scratch copy of `data/replay.duckdb` (a Criteo replay ledger, 669 campaigns, as of 2026-01-31), with the campaign table, range bars and one inspector panel. Spike files are in the scratchpad `tui-spike\` folder, outside the repo.

- Python: `spike.py`. Textual 8.2.8 (the latest `uv` resolved), run on the main venv with Textual installed only in a scratch venv. It calls `backend.choose()`.
- Rust: `rust\`. ratatui 0.30.2 with crossterm 0.29.0 (the one crossterm in the tree). It includes the desktop shell's `route.rs`, `service.rs`, `startup.rs` and `state.rs` unchanged, by `#[path]`, with no copy. It finds or starts `adperf serve` with the shell's `startup::run`, fetches `home` and `why/{id}`, and parses the JSON as `serde_json::Value`, since Rust has no contract types yet.

### Measured

Five runs each, median. Time from process spawn (an epoch stamp passed in) to the first frame and to the frame that holds the data. Both run headless (Textual's headless driver, ratatui's `TestBackend`), so no terminal paint is included. File cache warm, Windows 11, one machine.

| Measure | Textual (Python) | ratatui (Rust) |
|---|---|---|
| First frame, a service is running | 0.643 s (0.634 to 0.676) | 0.020 s (0.020 to 0.022) |
| Frame with the Overview data, a service is running | 0.676 s (0.665 to 0.697) | 0.033 s (0.031 to 0.039) |
| Frame with the data, no service (Python: `Local`, in process. Rust: it starts `adperf serve`) | 0.853 s (0.851 to 0.885) | 0.817 s (0.797 to 2.754; two of five runs took 2.0 and 2.8 s) |
| First frame, no service | 0.635 s | 0.022 s |
| Import cost | `import textual`: 0.29 s in the app, 0.34 s alone. `import adperf.backend`: 0.22 s in the app, 0.39 s alone. Bare Python: 0.03 s | none (static binary) |
| Size | Textual and its dependencies in site-packages: 15.8 MB, on top of the Python the engine already needs | 1.28 MB release binary (`lto`, stripped), one file |
| Build | none | 42 s cold release build, 2 jobs |
| Spike size | 169 lines Python, 27 lines for the test | 435 lines Rust. About 80 of them parse JSON that a generated type would replace |
| Headless snapshot | Textual `run_test` pilot, `export_screenshot()` to SVG. Also reads the screen as text | ratatui `TestBackend`, buffer read as text. Worked in the spike |
| Share of the desktop shell's code | None. Python re-implements the client in `backend.Remote` | 1,713 lines in four files used unchanged |

What limits each number:

- Textual's first frame is imports. 0.29 s Textual plus 0.22 s `adperf.backend` plus 0.03 s Python and the driver account for 0.64 s. The data then costs 30 to 50 ms because the service has the answer cached.
- Rust's 0.033 s is a loopback HTTP read of a cached answer. The 0.020 s first frame is process start and one draw.
- With no service, both pay the same price: Python start, engine import and DuckDB open, about 0.8 s. Textual pays it in process, Rust pays it in a child it starts. The Rust 2.0 and 2.8 s runs are the service start varying (disk or antivirus, not isolated); the median holds, the tail does not.
- `service.md` reports 1.5 to 5.7 s to start Python and import the engine, measured earlier. This unit saw 0.43 s warm for `import adperf.engine`. A first run after a reboot or with antivirus scanning will be several times slower for both stacks. That cold case was not measured.
- The Textual numbers include its Windows headless driver, which skips terminal paint. A real terminal adds some paint time to both stacks. Not measured.

### Trade-offs

| | Rust (ratatui + crossterm) | Python (Textual) |
|---|---|---|
| Startup with a service running | 33 ms to data. Feels instant | 0.68 s. Noticeable, mostly imports |
| Startup with no service | 0.82 s. Must start the service | 0.85 s in process, no service needed |
| Works with no service | No. It starts one, and the service stays up until idle exit | Yes, via `backend.choose()` and `Local`. No leftover process |
| Fit with the repo rule | The program is Rust. The numbers stay in the Python service | Everything in one language, but the program is Python |
| Shared with the desktop shell | State, route, service and startup code (1,713 lines) as a shared crate. One fix serves both | Nothing. Shares `backend.py` with the script commands instead |
| Contract types | None in Rust today. The spike read `serde_json::Value`. Real types need a generator from `docs/contract/v1.schema.json`, the largest new piece | Free. The pydantic models are the contract |
| Install and size | One 1.3 MB binary per OS. Needs a place to live: ship it with the app, as a release download, and next to the Python engine | `pip install` adds 15.8 MB. Fits the wheel. Python version risk: the Docker image is 3.15, Textual on 3.15 is not tried |
| Entry point | `adperf` with no arguments must choose before Python loads. Importing `adperf.cli` costs 0.39 s, so a Python entry point decides too late. Needs a thin Rust front binary, or the Python entry stays and execs the Rust one | `adperf` stays one Python entry. No-args path imports Textual lazily |
| Headless tests | `TestBackend` buffer plus `insta` snapshots in the cargo job that already runs. Pure `update` and `view` functions test without a terminal | Pilot, SVG snapshots through `pytest-textual-snapshot`, in the existing pytest job |
| CI and Docker | `app.yml` already runs `cargo fmt`, `clippy` and `test`. The engine image has no Rust toolchain, so Rust tests run in the app job, not the engine image | Textual joins `.[dev]`. Tests run where the other Python tests run, including the Docker `test` service |
| Widgets | Table, paragraph, block built in. The palette, the filter box, the sheet and the file prompt are hand written (`ratatui-textarea` helps) | DataTable, command palette, CSS layout and modal screens built in |
| API stability | ratatui is 0.x. Minor releases can break code | Textual is 8.x. Major bumps happen, fewer surprises |
| Accessibility | Same on both: a character grid, no tree | Same |
| Windows Terminal | Crossterm drives it with VT sequences. Not verified live | Textual's Windows driver. Not verified live |

### Recommendation

Build it in Rust with ratatui.

- The numbers do not argue for Python. With a service running, which is where the interface sits in daily use, Rust shows data in 33 ms against 0.68 s. With no service, the stacks tie at about 0.8 s.
- It follows the repo rule: the program is Rust, the numbers stay in Python. The terminal interface and the desktop shell become two clients of one Rust client crate over one Python service.
- The shared code is real and compiled: four of the shell's files built unchanged in the spike.

What Rust costs, and what the design does about each:

1. No in-process mode. A start can leave a service running. The idle exit (10 minutes) and the "quitting stops nothing" rule already cover it. Script commands keep their in-process path, so a machine with no way to start a service still has the full answer from `adperf run`.
2. Contract types. Generate Rust types from `docs/contract/v1.schema.json`, checked in and diffed in CI the way `pnpm check:contract` does for the app's TypeScript. This is the largest piece of work and comes before any screen.
3. The entry point. See [Entry point and packaging](#entry-point-and-packaging).
4. Hand-built widgets. Five small pieces (palette, filter, sheet, path prompt, range bar), each testable with `TestBackend`.

Choose Textual instead if any of these turn out true: a no-service, no-spawn mode is a hard requirement (a locked-down machine that forbids a background process), shipping a second binary per OS is judged too costly, or the Rust contract generator proves harder than estimated. The Textual spike is the evidence that fallback works: it rendered the same screen in 0.85 s with no service at all.

### Shared crate: what would move

Checked without building it. In `app/src-tauri/src`, `state.rs` (351 lines), `route.rs` (387), `service.rs` (312) and `startup.rs` (663) import only `std`, `serde`, `serde_json`, `sha1`, `ureq`, `windows-sys` and `libc`. A search for `tauri` in them returns nothing. Only `lib.rs` (230 lines) uses Tauri. The spike compiled the four files unchanged under a different crate, which is the proof.

To make a crate `adperf-client`:

- New Cargo workspace at `app/` with members `src-tauri`, `crates/adperf-client` and `crates/adperf-tui`. Today `app/src-tauri` has its own `Cargo.lock` and no workspace. The lock file moves to `app/`.
- Move the four files. Change `mod x;` to `pub mod x;` in the crate's `lib.rs`. The items are already `pub` and none is `pub(crate)`, so no visibility rewrite is needed.
- Move the dependencies `serde`, `serde_json`, `sha1`, `ureq`, `windows-sys`, `libc` and the dev dependency `tempfile` to the new crate. `src-tauri` keeps `tauri`, `tauri-build`, `tauri-plugin-os`.
- `service::fake::FakeService` is `pub mod fake` and `startup.rs` tests use it. Keep it public behind a `testing` feature so the TUI crate's tests can start a fake service too.
- `startup.rs` line 640 builds a `app/src-tauri` path in a test, and `default_serve_program` walks up from `CARGO_MANIFEST_DIR` looking for `.venv`. Both need the new manifest directory.
- `lib.rs` changes `use state::...` to `use adperf_client::...`. It keeps `Shared`, `Material`, the Tauri commands and the event relay.
- The cargo steps in `.github/workflows/app.yml`, `scripts/check.sh` and `scripts/check.ps1` run in `app/src-tauri`. They move to `app/` and use `--workspace`.
- New, not moved: generated contract types, a `Reading<T>` that classifies a reply into the six states, and an events client (the shell's long poll is inside `lib.rs` today).

## Module shape

Types first, since the states are a closed set. This is the sketch for the real build, not spike code. Rust.

```rust
pub enum Reading<T> {
    Fresh(Envelope<T>),
    Stale { answer: Envelope<T>, job: Job },
    Computing(Job),
    Failed { job: Job, say: Say },
    Refused { status: u16, say: Say },
    Empty(Reason),
}

pub enum Screen { Overview, Brief, Changes, Campaign(CampaignId), Record, Data }

pub struct Model {
    pub screen: Screen,
    pub as_of: Option<Day>,
    pub service: ServiceState,
    pub jobs: Vec<Job>,
    pub overlay: Option<Overlay>,
    pub readings: Readings,
}

pub enum Overlay { Why(EstimateId), Upload(UploadStep), Palette, Help, Jobs, Confirm(Decision), AsOf }

pub enum Msg {
    Key(KeyEvent),
    Read(Route, Reading<Payload>),
    Event(ServiceEvent),
    Startup(Startup),
}

pub fn update(model: Model, msg: Msg) -> (Model, Vec<Effect>)
pub fn view(model: &Model, frame: &mut Frame)
```

`update` is pure: it takes a model and a message and returns the next model and a list of effects (a read, a decision, an upload step). Effects run on worker threads and send `Msg` back. Because `update` and `view` have no I/O, every test runs against a `TestBackend` with no service. Shared client crate holds `Route`, `Reading`, the contract types and the events client. The interface crate holds `Model`, `Msg`, the screens and the keymap. A key table (`Keymap`) is the only place a binding is written, and Help, the hints line and the palette read from it.

For the Python alternative the same shape holds: `Reading` as a frozen union, screens as Textual `Screen` classes, `Backend` extended with the routes it lacks (see findings).

## Testing

Headless, no terminal, no service for most tests.

1. Unit: `update` is pure. Feed a `Msg`, assert the `Model` and the effects. Keys: `a` on a Brief row yields a `Confirm` overlay; `y` yields a `decision` effect with `approved`.
2. Render: draw with `TestBackend` at 80 by 24, 100 by 30 and 120 by 36. Assert the buffer text for the load-bearing parts (the range bar of a known row, the status line, each state's sentence), and keep snapshots (`insta`) for layout regressions. Assert text, not styles, plus a second render with `NO_COLOR` that must produce the same text.
3. States: one fixture per answer state, from recorded `Envelope` JSON. Fixtures come from `scripts/app_fixtures.py`, which already builds the app's fixtures, so the terminal interface and the app are tested against the same answers.
4. Integration: `adperf_client::service::fake::FakeService` serves canned replies for `hello`, `home`, `why`, `uploads/preview`, `uploads/commit`, `jobs`, `events`. One test runs startup and the first read through the real client against it, including the 401 re-read and the restart reset.
5. Contract drift: the generated Rust types are regenerated in CI and diffed against the checked-in file, the same gate the app has.

CI and Docker. The GitHub `app` workflow already runs `cargo fmt --check`, `clippy -D warnings` and `cargo test`. The interface crates join the workspace and run there, with no terminal, so a hosted runner is enough. The engine Docker image (`docker/engine.Dockerfile`) installs Python only, so Rust tests do not run in it and need no change there. `scripts/docker-test.sh` keeps running the Python tests and `serve_smoke.py` against the script commands, which this work does not touch. A new Python test pins that script commands never load the interface: `tests/test_startup_imports.py` already asserts the service and script modules do not load pandas, and the same pattern asserts none imports a terminal library.

For the Python alternative, the same plan with Textual: `run_test` pilot, `pytest-textual-snapshot` SVGs (the spike produced one with `export_screenshot`), and tests in the existing Python job and Docker `test` service. Snapshot SVGs depend on the Textual version, so it would be pinned.

## Entry point and packaging

`adperf` with no arguments has to decide to open the interface before the Python command module loads, and importing `adperf.cli` costs 0.39 s here. Two ways to do that in Rust:

- A. A Rust front binary named `adperf`. With no arguments and a terminal it runs the interface. Otherwise it runs the Python engine's script commands (`adperf-engine` or `python -m adperf`) with the same arguments and stdio. The Python package keeps `serve`, the script commands and all numbers.
- B. The Python `adperf` entry stays, checks for no arguments and a terminal in a tiny module that imports nothing heavy, and runs the Rust binary found next to it.

Recommendation: A for the desktop bundle (the shell already bundles Python as a sidecar and finds it with `default_serve_program`) and B while the Rust binary is not yet shipped everywhere, so the script commands never change. This is an open question for the owner below.

## Findings from the spikes

Things the spikes found that change the build, beyond the numbers.

1. `backend.Backend` has no `home`, `campaign`, `segments`, `jobs` or `events`. The Python spike called the private `Remote._answer` and `engine.answer_home` directly. A Python interface needs those on the protocol. The Rust interface does not touch `backend.py`.
2. `Remote._answer` waits out a 202 and returns the fresh answer, so the stale and computing states never reach a caller. An interface that shows the old numbers while updating needs the six-state `Reading`, not the waiting call. The script commands rightly keep waiting.
3. On the `app-upload` branch `Remote._answer` turns the new `Empty` envelope into an `EmptyLedger` exception carrying only the sentence, dropping `reason.next_steps`. That is right for a script command and wrong for the interface, which wants the next step as an action.
4. `NextStep.command` is a typed command line (for example `adperf ingest upload FILE --known-at ...`, `engine/_say.py:386`). A person in the interface should see an action ("Choose an export, `u`"). A minor contract change would add an action code beside `command`.
5. In process, the first answer on a cold ledger took 6.6 s (the first `run` on the replay ledger, 14,755 estimates logged). A Local mode would draw the computing state for that long with no job events. A service gives the job sentence and `events`.
6. The spike's one global bar scale makes small campaigns two cells wide (most rows in the sample). The app's table does the same. A per-row scale reads better in a table of 30 rows and loses cross-row comparison; the numbers columns keep the magnitude. Open question.
7. `Route::Why` and `Route::Home` build requests without a contract type, so the spike's Rust is an untyped read. It worked on a real answer, which shows the transport is complete and the typing is the missing piece.
8. Starting the service from a child inherits the caller's inheritable handles on Windows. A harness that captured the interface's output through pipes hung until the service exited. The measurement script redirected to the null device. A real shell is unaffected, and the launcher should create the child with `bInheritHandles` off or null all three streams, which `ServeProcess` already does for stdin, stdout and stderr.

## Not verified

- Windows Terminal, iTerm2, Terminal.app and Linux rendering, live. Only headless buffers were produced. The user's main monitor was not touched.
- Cold start after a reboot, with antivirus scanning.
- ratatui's startup in a real terminal (paint time), and Textual's.
- Textual on Python 3.15, and ratatui behaviour in tmux.
- The `insta` and `pytest-textual-snapshot` workflows were named from their documentation and not run here.

## Retiring the CLI name

The user's direction: the terminal interface is the human interface, and the non-interactive subcommands are "script commands". Nothing in this unit renames anything. A later unit does the sweep. This is its list. Counts are from a word search for the three letters, case-insensitive, on `3b4abff`.

Third-party names are not ours and stay: `@tauri-apps/cli` in `app/package.json` and `pnpm-lock.yaml`, and "Google Cloud CLI" in `README.md:140`.

Where a reader or user sees the name:

| Place | Mentions | Proposed wording |
|---|---|---|
| `README.md` | lines 235, 348, 382, 395 (the module list, "not CLI commands", "docstrings of CLI commands", "the CLI and `adperf serve` run in a container") | "script commands", "commands module" |
| `docs/roadmap.md` | line 22 ("the CLI and the app are both clients") | "the terminal interface, the script commands and the app" |
| `docs/design/interface.md` | 14 mentions: title "adperf interface: CLI and desktop app", the architecture diagram label `adperf CLI`, "CLI" section heading and its table, the Startup and Decision text | Retitle "adperf interface: terminal, script commands and desktop app". The "CLI" section becomes "Script commands" and points here for the terminal interface |
| `docs/design/engine-core.md` | 7 mentions, including "The CLI command, in full (`cli.py`)" and the flow `cli -> engine.run` | "the script command", `commands.py` |
| `docs/design/contract.md` | 2 mentions: `adperf.cli` in the import rule, and "The CLI text prints the head line once" | `adperf.commands`, "The script command's text" |
| `docs/design/service.md` | 2 mentions ("The CLI is a client of it") | "The terminal interface and the script commands are clients of it" |
| `docs/design/architecture.html` | 3 mentions: the subtitle, a diagram label, "so the CLI and the app cannot corrupt" | Same wording as `interface.md`. Edit in the same change, as that page's own rule says |
| `docs/architecture.md` | line 62 (`name`: "CLI identifier and landing folder name") | "script command argument and landing folder name" |
| `docs/findings/*.md` | 13 mentions in six dated findings (calibration, change-detection, segment-defaults, thin-segments, answer-cache, cold-run-profile) | Leave. They are dated records of measurements. `2026-12-cold-run-profile.md` lines 73 and 74 name the module `adperf.cli` and should get a one-line pointer to the new name |
| `CLAUDE.md` (repo) | line 17 ("CLI command docstrings" as an allowed docstring form) | "script command docstrings" |
| `src/adperf` user-facing strings | None say the three letters. They name commands: `engine/_say.py:386`, `engine/_say.py:550`, `engine/_brief.py:139`, `engine/_run.py:208`, `engine/_ledger.py:498`, `analysis/ctr_baseline.py:121` ("run `adperf run` first", "run `adperf ingest upload`") | Keep as script commands in the strings the script commands print. For the interface, add an action code beside `NextStep.command` (finding 4) so the interface shows the action |
| `src/adperf/cli.py` help text | `typer.Typer(help="Local-first ad performance analytics.")` and each subcommand docstring. No mention of the name | Unchanged. Add a line saying bare `adperf` opens the interface |
| The app's copy | No mention in `app/src`. The startup view prints `failure.command` and next steps pass through as text | Nothing now. If next steps become actions, the app changes with them |

Code identifiers that carry the name:

| Identifier | Where | Proposed |
|---|---|---|
| Module `adperf/cli.py` (541 lines) | `src/adperf/cli.py` | `adperf/commands.py`. `typer` stays inside it |
| Entry point `adperf = "adperf.cli:app"` | `pyproject.toml:36` | `adperf = "adperf.commands:app"`, or, with the Rust front binary (option A), the console script becomes `adperf-engine` and the front binary takes `adperf` |
| `tests/test_cli.py`, `tests/test_cli_client.py` | tests | `tests/test_commands.py`, `tests/test_commands_client.py` |
| `from adperf.cli import app` | 11 test files: `test_answers`, `test_brief`, `test_changes`, `test_cli`, `test_cli_client` (two places, one inside a string), `test_ledger_split`, `test_segment_ranking`, `test_service` (and `-m adperf.cli` at lines 543 and 553), `test_upload_preview` (also monkeypatches the string `adperf.cli._interactive`), `test_views` | Same imports from `adperf.commands` |
| `tests/test_startup_imports.py` | imports `adperf.cli` in `MODULES`, and the test name `test_starting_the_service_or_cli_does_not_load_pandas` | `adperf.commands`, and a name with "script commands". Add the new interface module to the list when it exists (a Python alternative) |
| `docs/design/contract.md` rule "the package imports nothing from `adperf.cli`" | docs | Same wording with the new module name |
| `scripts/`, `docker/`, `.github/` | None import the module. `docker/serve_smoke.py` uses `http.client` and the word is not the name | No change |
| Graph and caches | `graphify-out/` mentions `cli.py` | Rebuilt by `graphify update .` after the rename |

What renaming the entry-point module touches: `src/adperf/cli.py` (the file), `pyproject.toml:36`, the 11 test files and their imports, the one monkeypatch string in `test_upload_preview.py`, the two subprocess `-m adperf.cli` calls in `test_service.py`, `tests/test_startup_imports.py`, the doc rule in `contract.md`, and `2026-12-cold-run-profile.md`. An installed copy of `adperf` (a virtualenv, a Docker image, the app's sidecar) holds the old console script until it is reinstalled: `pip install -e .` rewrites it, and the engine image rebuilds on `COPY src`. Keep a one-line `adperf/cli.py` that re-exports `app` for one release if an outside script runs `python -m adperf.cli`; delete it after, per the repo's rule against compatibility layers. The sweep is a rename plus import edits with no behaviour change, so one pull request with `check.sh --full` as its gate is enough.

## Open questions for the owner

1. Stack. Rust is recommended on the numbers. It depends on accepting that the interface cannot run without a service and that the contract needs generated Rust types first. Say if a no-service mode is a hard requirement; that would flip the choice to Textual.
2. Entry point. A Rust front binary named `adperf` (option A) restructures packaging: the Python engine becomes the engine and `adperf-engine`. Option B keeps the Python entry and execs the Rust binary. Which?
3. Should the interface start a service when none runs (recommended), or refuse and tell the person to run `adperf serve`?
4. Range bar scale: one shared scale across rows (the app's choice, small campaigns shrink to two cells) or per row?
5. Engine work for the interface: an action code beside `NextStep.command`; the engine work 1 to 5 in `interface.md` still apply (undo, retry a failed recompute, uploads list, job progress).
6. `app-upload` is unmerged. The upload flow here assumes its contract 1.8.0 (`Empty`, `platform_detected`, `platform_choices`). If it changes, step 2 of the flow changes.
7. Before release, someone should run the two spike binaries in Windows Terminal by hand. The spike did not, to leave the main monitor alone.
