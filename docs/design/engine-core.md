# adperf engine core: candidate 2, the two-ledger engine

The type sketch this design was built from maps one to one onto `src/adperf/engine/`. The Synthesis decision section lists the amendments made to it.

## Problem

The engine must take anyone's ad export, keep its segment breakdown, say what the data supports, answer per segment with intervals, forecast late conversions, log every forecast, explain every answer, and later score its own forecasts and correct itself. The first proof replays 30 days of Criteo data, so the whole engine must also run "as of" a past day.

Three facts about today's code make the shape non-obvious.

- The upload schema has no segment columns. An export broken down by device collapses onto one `(date, ad)` key and the mart sums it. Two exports of the same days with different breakdowns overwrite each other.
- The staging view keeps only the latest load per key. The earlier value of a cell is lost. That earlier value is exactly what three features need. The delay curve is "conversions seen at age 1 day over conversions seen at age 7 days". A forecast's outcome is "the same cell, read a week later". Time travel is "the cell as it was on day D".
- Nothing is derived from data. `Capability` is a hand-written label, there is no prediction storage, and the research code prints JSON.

Constraints kept: one DuckDB file with a single writer, loads idempotent by Parquet checksum (`loading.load_parquet`), mapping through `mappings/*.yaml`, a typer command module.

## Usage (caller's view)

```console
$ adperf ingest upload meta_by_device.csv --platform meta
upload 3f9a1c2e  known 2026-11-11  breakdown: device  1,240 rows
  matched   device <- "Impression device", spend <- "Amount spent (JPY)", ...
  warn      unparsed_numbers: 3 cells in "Purchases" were not numbers, e.g. "n/a*" on row 88

$ adperf ingest upload meta_by_age.csv --platform meta      # header "Age" not in the mapping
refused: 310 rows share a day and an ad with another row. The file is split by a column
that was not mapped ("Age"?). Map it with --dimension age="Age" and upload again.

$ adperf capabilities
yes  Which ad is best in each segment            by device (ads)
no   Where recent conversions will land          Upload the same date range again in a few
                                                 days; the engine learns your conversion
                                                 delay from the change.

$ adperf ingest upload meta_totals_nov18.csv --platform meta --as-of 2026-11-18
$ adperf run                      # as of the latest upload, not the wall clock
as of 2026-11-18   14 forecasts logged, 22 segment answers, 1 recommendation
  e41b7a  Spring Sale, 17 Nov: about 131 conversions once late ones arrive (80% range 112 to 156). 96 so far.
  ...
  r-09c2  In device mobile, favour "Video B" over "Static A".     [pending]

$ adperf explain e41b7a
Spring Sale will likely finish 17 Nov at about 131 conversions (80% range 112 to 156).
  - 96 conversions had arrived 1 day after delivery.
  - One day in, this campaign has usually seen 71% of its final count (from 412 of its own
    conversions, pulled toward the 68% seen across all campaigns).
  - 96 / 0.71 = 135. Earlier 1-day forecasts ran 3% high, so this one is lowered to 131.
  - At 131 conversions the day's cost per conversion is JPY 1,240, not the JPY 1,690 it shows today.
  Track record: of 212 earlier forecasts made 1 day in, 78% landed inside their range.
  The range above is widened to match.

$ adperf track-record
analysis              made at   n    in range (target 80%)   median error: engine / uncorrected / naive
delay_forecast@1[horizon=7]  age=1d  212  81%                   7% / 9% / 26%

$ adperf recommend approve r-09c2
$ adperf run --as-of 2026-11-14          # time travel: answers exactly as they were that day
$ adperf replay criteo --days 30 --warehouse data/replay.duckdb
```

The script command, in full (`commands.py`):

```python
@app.command("run")
def run_cmd(as_of: datetime | None = typer.Option(None, "--as-of")) -> None:
    with _friendly_errors(), _warehouse() as con:
        report = engine.run(con, as_of=as_of.date() if as_of else None)
    for est in report.estimates:
        typer.echo(f"  {est.estimate_id[:6]}  {engine.explain(con, est.estimate_id).headline}")
```

The replay proof (`scripts/replay_criteo.py`), which is also the acceptance test:

```python
src = duckdb.connect(str(settings.warehouse_path), read_only=True)
con = connect(Path("data/replay.duckdb"))
rows = engine.replay(con, engine.criteo_daily_snapshots(src, days=30))
for r in rows:  # coverage vs nominal, and error: corrected vs raw vs naive, from one pass
    print(
        r.analysis,
        r.stratum,
        r.n,
        r.coverage,
        r.median_ape_corrected,
        r.median_ape_raw,
        r.median_ape_baseline,
    )
```

A new analysis, written by the next contributor (the whole of what they touch):

```python
@dataclass(frozen=True)
class SpendPacing:
    title = "Whether spend is on track for the month"
    key = AnalysisKey("spend_pacing", 1)
    requires = (has("spend"),)

    def scopes(self, prof):
        return [Scope(TOTAL, "campaign")]

    def run(self, snap, scope) -> list[Finding]:
        cells = snap.totals("campaign")
        ...  # return Findings; set commitment=Commitment(Target(...), baseline, stratum) to be scored
```

Adding it to `ANALYSES` gives it capability detection, logging, correction, scoring, explanation and replay. It writes no SQL and never sees the calibration.

## Shape

**Two append-only ledgers, and everything else is a query on `as_of`.**

| Stored fact | Table | Key |
|---|---|---|
| "Upload U, known on day K, said cell X had these counts" | `raw.upload_delivery` (existing table, four new columns) | Parquet checksum |
| "On day D, given snapshot S, analysis A answered question Q with V" | `engine.estimates` (new) | content hash |
| "The person approved or rejected recommendation R" | `engine.decisions` (new) | recommendation id |

Current delivery, capabilities, outcomes, scores, calibration, the track record and recommendations are not stored. Each is a pure function of the ledgers and a date. `engine.uploads` holds one descriptive row per upload (matched headers, quality report).

**Segments.** A row gains `breakdown` (`""`, `"device"`, `"device+placement"`) and `segment` (`""`, `"mobile"`, `"mobile|feed"`). A cell is `(date, entity, breakdown, segment)`. Rows of different breakdowns are different cuts of the same delivery and are never summed together. `Breakdown` keeps its dimensions sorted, so the same split always has the same key. Dimension names come from one dict, `DIMENSIONS`. `hour` is a dimension, so hourly exports need no new grain. Two rows with the same cell key in one file block the upload, which turns today's silent sum into a message that names the fix. `Snapshot.totals()` is the one place that picks which cut represents the total.

**Names.** A subject's display name is looked up by its key across every upload known on the as-of date, not only in the upload that produced the cell. The latest `known_at` that carries a non-empty name wins; ties go to the later load, then to the name in alphabetical order. A cut with no name column shows the name another upload gives that key, and the key itself only when no upload names it. `Snapshot.cells()` and `Snapshot.totals()` apply this rule through one CTE, so every surface reads the same name.

**Time.** A row gains `known_at`, the day that version of the cell was known. The upload sets it (`--as-of`, default today, read once by the script command). The table macro `engine.delivery_as_of(d)` returns the latest version of each cell with `known_at <= d`. `Snapshot` wraps it and is the only way an analysis reads delivery, so reading the future is not expressible. I ran the DDL and the macro in DuckDB. The same cell uploaded with 4, 9 and 12 conversions reads back as 4, 9 and 12 at the three dates, and the device cut stays separate.

**Capability.** A capability is the verdict of an analysis's own `requires` on a `DataProfile` measured from the snapshot. `detect()` is the only evaluator. Its output prints in `adperf capabilities` and gates `run`. An unmet requirement returns a sentence telling the person what to upload. The old `sources.base.Capability` enum is a catalogue tag for public datasets. Rename it `Topic` and drop it from `UploadCsv` in the same change, so the word has one meaning.

**Analysis.** An analysis declares `key`, `requires`, `scopes` and returns `Finding`s. A `Finding` has a subject (entity, segment), a metric, an interval, `Evidence` with ordered `Step`s, and flags. A forecast adds a `Commitment`: the `Target` window and resolve date, a naive `baseline`, and a calibration `stratum`. A forecast without those three cannot be built, and the table has `CHECK`s for the same rule (run in DuckDB: a prediction with no baseline, or resolving on its own run date, is rejected).

**Prediction log row.** `estimate_key` hashes the question (analysis, subject, metric, target window, as_of). `estimate_id` hashes the key plus `snapshot_id` and the calibration used. No wall clock is hashed. Same inputs give the same id and `INSERT OR IGNORE` makes the re-run a no-op. The row stores the raw interval, the corrected interval, the baseline and the correction, so "did self-correction help" and "did we beat naive" are column comparisons on one row.

**Outcome and score.** A `Score` is derived by `_ledger.scores(as_of)`. The outcome is the target's metric over the target's cells, read from the first upload that restated the target window on or after `resolves_on`. No such upload means not scored yet. A late upload needs no backfill.

**Recalibration.** `calibrate(scores before as_of)` returns, per (analysis, stratum), a bias multiplier and an interval widening, shrunk toward "no change" when few predictions are scored. It is recomputed each run and stamped on every estimate row (`cal_bias`, `cal_widen`, `cal_n_scored`, `cal_coverage_before`). It is fitted on raw forecasts, so it does not chase its own corrections. It uses only predictions made before `as_of`, so re-running a day is stable.

**Explain.** `explain(id)` renders templates keyed by `Step.code` and `Flag` from the estimate's own row, plus the quality reports of the uploads the row names. It reads no delivery data, so the explanation of a past answer cannot drift.

**Flow.** `commands -> engine.run -> {_ledger.snapshot, _analyses.detect, analysis.run, _calibration.calibrate, _ledger.append_estimates}`. Three files deep at most.

**Module map** (by what each knows, not by pipeline stage):

| Module | Owns |
|---|---|
| `engine/__init__.py` | The public functions: `prepare_upload`, `commit_upload`, `ingest_rows`, `capabilities`, `run`, `explain`, `track_record`, `decide`, `replay` |
| `engine/_types.py` | Vocabulary: `Breakdown`, `Segment`, `Metric`, `Finding`, `Commitment`, `Estimate`, `Score`, `QualityReport` |
| `engine/_ledger.py` | All SQL and all engine tables. `DELIVERY_SCHEMA`, `Snapshot`, `scores` |
| `engine/_analyses.py` | `DataProfile`, `Requirement`, `detect`, `ANALYSES`, the two analyses |
| `engine/_calibration.py` | `calibrate`, `correct`, `scorecard` |
| `mapping.py` (existing) | Adds dimension aliases to the YAMLs and returns the `Breakdown` and parse-failure counts |

**Interface depth.** The caller learns eight functions and one date parameter. Behind them sit bitemporal reads, cut selection, requirement evaluation, shrinkage, delay curves, id hashing, outcome matching, calibration and prose. Callers never coordinate stages. `run` does profile, detect, analyse, correct and log in one call, and needs no `adperf build` first. No DuckDB row or pandas frame crosses the public surface except the connection going in and the frame going into `ingest_rows`.

**Red-flag screen.** Underscore modules are private, with a test that fails on `from adperf.engine._` anywhere outside the package (importable internals). `prepare_upload` maps and checks, `commit_upload` writes the prepared object, and `ingest_rows` is normalise then commit, so there is one way in (two ways to do one task). `DELIVERY_SCHEMA` renders the view, the macro and `UNIFIED_COLUMNS`, and `ANALYSES` is the single list (hand-synced lists). Only `_ledger` writes (split ownership).

Principles applied. Foundational thinking: the ledgers were chosen by tracing five access paths (as-of cells, value-by-age, outcome lookup, calibration group-by, explain by id) and none needs a second index. Make operations idempotent: content-hash ids, and a crash between the Parquet load and the `uploads` row is repaired by running again. Separate before serializing: there is no mutable calibration or score table for a run and a late upload to race on. Boundary discipline: files are parsed and checked in `ingest_*`, and analyses are pure functions of frames. Encode lessons in structure: `Commitment`, the `CHECK`s and the duplicate-cell block replace instructions.

## Synthesis decision

Four runners (Opus, Fable, Sonnet, Haiku) converged on one core: delivery facts stamped with when they were known and never overwritten, every output a pure function of what was known on one date, predictions inserted once by content hash, calibration derived from scores and never stored. The cross-judge (Fable, read-only) and the orchestrator independently picked **candidate 2 (Fable)** as the base. It is the only candidate that extends `raw.upload_delivery`, `loading.load_parquet` and the mapping YAMLs instead of building beside them. It stores the least state. Capabilities cannot drift, because a capability is the verdict of an analysis's own `requires`. `explain` reads one row. Its 7-day horizon with 8 restated days fits a 30-day replay and bounds storage.

Amendments to the base, which the sketch files must be read with (they override the sketch where they conflict):

1. **First write wins per `estimate_key`** (from candidate 1). The answer that stood on `as_of` is the earliest row logged for that key. A rerun whose inputs changed (a backdated upload) inserts nothing and reports `BACKFILL_DRIFT` in the run report. Scoring never prefers a later row, and `logged_at` is no longer a tie-break.
2. **Several baselines per prediction** (candidates 1 and 3). `Commitment.baselines: dict[str, float]` replaces `baseline: float` and must contain `"naive"`. For the delay forecast: `naive` = conversions seen so far, `pooled_curve` = seen / pooled share (no campaign shrinkage). Stored as `baselines MAP(VARCHAR, DOUBLE)` and kept non-null for predictions by the existing CHECKs. `ScorecardRow` reports median error per baseline.
3. **One cut per series.** `Snapshot.totals()` and `restatements()` choose the cut per `(platform, account, entity)` once, from the uploads known at `as_of` (the total cut if any upload of that entity has it, else the coarsest breakdown), and use that cut for every version, so a change of cut between uploads cannot look like late conversions.
4. **`Verdict`** (from candidate 4): `LOWER | HIGHER | NOT_DISTINGUISHABLE`, the only input to comparison wording. `_recommend` and the ranking explanation may say "better" or "favour" only from a non-overlapping verdict.
5. **Structural tests** (candidates 3 and 4). (a) A no-leak property test: ingest a 10-day slice, run at day 6, alter every upload with `known_at` > day 6, rerun day 6, and assert identical estimates and ids. (b) A test that fails if any module under `adperf/engine/` calls `date.today`, `datetime.now` or `time.time`. (c) An import-boundary test that fails on `from adperf.engine._` outside the package.
6. **Subtractions.** Drop `run(self_correct=...)`: raw and corrected values are on every row, so the comparison needs no switch. `criteo_daily_snapshots` leaves the public `__all__` and lives in `scripts/replay_criteo.py`. The upload flag is `--known-at` (not `--as-of`), so one flag name means one thing.
7. **One `upload_id` rule.** `upload_id = sha256(original file bytes or canonical frame bytes, platform, breakdown key, known_at)[:16]`, written as a Parquet column, so `load_parquet`'s checksum and the id agree.

8. **The platform key is `auto` unless you override it.** `adperf ingest upload`, the raw `uploads/preview` route and the app all default to `auto`: the engine picks the platform from the headers, and if that platform's mapping cannot read the file it reads it as `generic` and says so (`platform_detected` is false). The platform is part of the entity key and of the `upload_id`, so the same file is one series however it arrived. Ledgers loaded before this default, which read most files as `generic`, keep that key. Uploading the same dates again under a detected platform starts a separate series; nothing migrates the old rows. Pass `--platform generic` to keep extending an old generic series.

Rejected from the losers: candidate 3's 7-quantile `Dist` (more scoring than v1 needs; revisit when interval levels beyond 80% are reported), candidate 3's analyses applying calibration themselves (leaks the engine's job into every analysis and fits calibration on calibrated output), candidate 4's two-handle `Engine(store, log)` (non-atomic on a single-writer file), candidate 4's `MATURITY_DAYS = 30` (nothing would mature in a 30-day log), candidate 1's per-snapshot full restatement (quadratic storage) and its separate snapshot idempotency beside `_load_log` (two ways to do one task). Rankings stay unscored in v1: logging next-window rates as predictions (candidate 1) is the first follow-up once the delay correction can be applied to them.

Verification of the synthesized design happens in Phase D: the structural tests above, and the Criteo replay scorecard.

## Tradeoffs accepted

- We accept recomputing scores and calibration on every run in exchange for no state to migrate, backfill or corrupt. At replay scale this is one join over a few thousand prediction rows.
- We accept storing every restatement of every cell in exchange for delay learning, outcomes and time travel coming from one mechanism. The Criteo replay restates only the last 8 days each day to bound it.
- We accept that the delay forecast is unavailable until the person uploads the same dates twice, in exchange for learning their own delay from their own data. `capabilities` tells them so on day one.
- We accept two string columns for segments over typed per-dimension columns in exchange for one cell key that works for any breakdown. A query for "all mobile cells across breakdowns" must parse the key. No current analysis asks that.
- We accept that a cell absent from a newer upload keeps its old value in exchange for partial exports (one campaign) not erasing the rest.
- We accept a new answer row when any upload changes `snapshot_id`, even if the numbers are equal, in exchange for a simple id rule. The latest row per `estimate_key` is the one scored.
- We accept that CPA is shown but not logged as its own prediction in exchange for never scoring one outcome twice.

## Alternatives considered

- **Stateful pipeline with stored scores and a calibration table.** Tables `predictions`, `outcomes`, `scores`, `calibration_state`, each updated by its own command (`adperf score`, `adperf recalibrate`). It lost because time travel then needs every table versioned by run date, a late upload needs a backfill order, and the caller must run stages in sequence. It exposes the stage order to callers and hides little.
- **Wide segment columns** (`device`, `placement`, `age`, ... on every row, NULL when unused). It lost because NULL then means both "all devices" and "not split by device", so a total row and a breakdown row look the same to `GROUP BY` and get summed. It also makes each new dimension a schema change in four places.
- **Analyses as SQL files gated by `-- requires:`**, reusing the build. It lost because requirements here are about data (re-uploaded dates, event counts), not table existence, and because intervals, evidence steps and commitments would have to be built in SQL. The interface would be small but it would hide almost nothing.

## Implementation reconciliation

Where the code differs from the sketch and the amendments, and why. None of these recurred enough to suggest the design is wrong.

- **`ensure_schema` is public.** The import-boundary test forbids `adperf.engine._ledger` outside the package, so `adperf.engine` exports it. `ensure_delivery_table` is the `raw.upload_delivery` part of it. The warehouse calls only that part, so `raw.upload_delivery` always exists there and the empty-warehouse build test expects the two upload views to build empty instead of being skipped. See the ledger split below for the rest.
- **The mart reads only the total cut.** `stg_upload_delivery` filters `coalesce(breakdown, '') = ''`. This is the smaller correct change than rebuilding the mart on `Snapshot.totals()`. An entity uploaded only as a breakdown is absent from the mart; the engine still sees it through the cut rule.
- **First write wins is a table constraint.** `estimate_key` is `UNIQUE`, so `INSERT OR IGNORE` keeps the first answer. `append_estimates` returns `(added, drift)`, and `run` turns a non-zero drift into a `BACKFILL_DRIFT` issue in `RunReport.quality` and returns the stored answers. `logged_at` is never read.
- **Outcome matching includes the entity.** The first upload on or after `resolves_on` must restate the target's cells for the same platform, account and entity, read through the same one-cut-per-series rule as `Snapshot`. This answers the open risk about exports filtered to one campaign.
- **`restatements` returns every version up to `max_age_days`.** The delay forecast reads "seen at age a" as the latest version at or before age a, and "at the horizon" as the first version at or after the horizon, so uploads with gaps still work. It asks for twice the horizon.
- **The delay forecast skips cells with nothing seen.** With zero conversions the curve has nothing to scale. The scorecard covers only cells with at least one conversion when the forecast was made.
- **Interval model.** Log-normal around the point. Its spread is the scatter of matured "final / forecast" ratios at that age (series with 20+ final conversions), plus a Poisson term for the conversions still to come. The ranking uses a logit-normal approximation of the Beta posterior quantiles, because SciPy is not a dependency.
- **Calibration widens each side separately.** Delay intervals are asymmetric. `calibrate` measures how many of the interval's own half-widths (below or above) each outcome landed, and `correct` scales each side by `widen`. The corrected point and lower bound never drop below the naive count.
- **`ScorecardRow.weighted_ape`.** Added beside the medians: total absolute error over total actual, per forecast. Most Criteo campaign-days have a handful of conversions, so a median over cells can say nothing about where the volume is.
- **`segmented()` requirement.** A ledger with only totals reports "upload an export broken down by a segment" for the ranking, instead of listing nothing.
- **Recommendations are re-derived from logged answers.** `decide` reads the estimates logged for `as_of` and applies `_recommend` again; it does not rerun analyses. The id is `r-` plus a hash of the rule and both estimate keys.
- **`snapshot_id`** hashes the distinct upload ids of observations known on `as_of`, so rows loaded before the engine (identified by their Parquet file name) count too.
- **The unmapped-column hint** is computed in `prepare_upload`, which has the unmatched columns: the first one whose values differ inside the colliding rows. A name outside `DIMENSIONS` is suggested with an `x_` prefix.
- **Upload Parquet is transient.** `append_upload` writes it to a temporary directory, loads it with `load_parquet` and deletes it; the ledger holds the rows. `commit_upload` archives the original under `data/raw/upload_csv/<known_at>/originals/`, using the known date so the engine reads no clock.
- **Not done in this change.** Renaming `sources.base.Capability` to `Topic`. `check_snapshot` (cut mismatch, restated down, date gaps). An `adperf replay` script command; the Criteo replay is `scripts/replay_criteo.py`, per amendment 6.

### Second round (12 Nov 2026)

Accepted by the orchestrator after review of each change and a replay of the merged code. Evidence is in `docs/findings/2026-11-thin-segments.md` and `2026-11-delay-horizons.md`. These supersede the notes above where they conflict.

- **Segment answers are scored** (`segment_ranking@2`). Each ranking cell logs two findings: the unscored answer about the window, and a forecast of the cell's rate over the next 7 days, resolving 14 days later, with baselines `naive` (the raw rate) and `segment`. This closes the "rankings stay unscored in v1" item of the synthesis decision. Recent clicks count at the usual matured share of conversions, and the forecast's range carries learned week-to-week drift. Strata are `thin` and `usable`.
- **The delay forecast covers days with nothing seen yet** (`delay_forecast@2[horizon=H]`). The forecast is a gamma-Poisson update of clicks times the campaign's conversions per click, not seen / share. Zero-so-far days have their own strata (`age=Nd,none_seen`). The old forecast survives as the `own_curve` baseline beside `naive` and `pooled_curve`. This reverses "the delay forecast skips cells with no conversions seen yet" above.
- **`correct()` floors only counts.** Flooring a rate at what is already seen would pin it to the raw rate.
- **`ScorecardRow`** adds `actual_sum` and `forecast_sum`, because where most outcomes are zero only totals are meaningful.
- **First write wins is enforced by an anti-join insert**, with the `UNIQUE` constraint on `estimate_key` unchanged. The bulk insert was the replay's bottleneck (11.9 s to 0.16 s for 9k rows).
- **`engine` exports `Metric`**, so a ranking on another metric can be built through the public surface.
- **A cost sentence needs spend.** The `delay.cost` step is emitted only when the upload has spend, so a file without it no longer explains a cost per conversion of 0.00.
- **Open after this round.** `_pooled_share_by_age` (ranking) repeats part of the delay curve and should share one implementation with `DelayForecast`. Calibration works in `log(x + 0.5)`, which suits counts and is nearly inert for bias on rates; a rate-aware scale is needed. One calibration setting per age stratum is too coarse: on GA4 the ranges over-cover small cells and are right for larger ones, so strata should include cell size. Scores and calibration are still recomputed from all history on every run (about 55 s per day late in a 60-day replay). `adperf run` lists segment forecasts before delay forecasts.

### Third and fourth rounds (23 to 24 Nov 2026)

Accepted by the orchestrator after review, a merge of each change onto the others, and the full test suite. Evidence is in the findings named on each line. These supersede the notes above where they conflict.

- **Default analyses** (`ANALYSES`): two segment rankings, on click rate and on conversion rate, of which the data profile picks one; the 7-day and 30-day delay forecasts; and the campaign total. Change detection runs on demand (`adperf changes`), outside `ANALYSES`, so it never adds to `run`'s output or cost (`2026-11-change-detection.md`).
- **Segment ranking** (`segment_ranking@3`) compares segments inside one campaign, never campaigns against each other. `metric` is required. Cost per conversion is shown only from 40 conversions (`2026-11-segment-defaults.md`).
- **Campaign total** (`campaign_total@1`, new): the sum of a campaign's recent day forecasts, with a range that adds the correlation between its days, learned forward from matured days. Cost per conversion is logged as its own prediction here, which reverses "CPA is not logged separately" for totals only. Scoring sums counts over several days instead of averaging them, a bug the totals work found (`2026-11-campaign-totals.md`).
- **Two horizons.** The delay forecast runs at 7 and 30 days. `horizon_name` holds the placeholder for the word "final". `Analysis.title` is a property (`2026-11-two-horizons.md`).
- **Scores are memoised** in `engine.score_memo`, keyed so that a stored outcome is reused only while the uploads it was read from are unchanged. This reverses "no stored score" in the synthesis decision for performance. Time travel and backdated uploads stay exact, proved by a test against a full recompute (`2026-11-two-horizons.md`).
- **Every commitment records its size** (`Commitment.events`, the events its outcome is counted from). Calibration adds a range multiplier per (analysis, size band) on top of each stratum's fit, measures a rate's range on the event count, and no longer moves a rate's point. Totals made before 14 matured days have their own stratum (`2026-11-calibration.md`).
- **`_window_correlation` returns `(rho, forward)`**, whether the correlation was learned forward or in-sample, which calibration uses to split strata.
- **The brief** (`engine.brief`, `adperf brief`): open recommendations ranked by the low end of their effect range (clipped at zero), then confidence; capped at a placeholder of 5. Approved recommendations become follow-ups scored against the next week. Follow-up is a view on existing scores and stores nothing. Decided advice is matched by campaign and the two segments, because recommendation ids change daily (`2026-11-brief-and-follow-up.md`).
- **Change detection** (`_changes.py`, new): a campaign's move between two windows is called a real shift, within normal variation, or too early, from delay-corrected totals against day-level noise. Each call logs a forecast of the next window, scored by call (`2026-11-change-detection.md`).
- **The engine type-checks.** `tests/test_types.py` runs mypy on `adperf.engine` with every test run. The two contract changes above (`_window_correlation`'s return, `Commitment.events`) broke change detection when the branches met, and only a type check finds that before the code runs.
- **Open after these rounds.** Segment click-rate ranges and change-detection ranges still under-cover (about 70% and 52 to 66% on Criteo). Totals expecting under one event cannot reach 80% coverage. `_pooled_share_by_age` is still duplicated. The 30-day forecast is weak early on GA4. The interface contract (`docs/design/interface.md`: `adperf serve`, `--json`, `upload` preview) is not built, and the script commands still use today's command names.

### Structure (Nov 2026)

A behaviour-preserving reshape before the service and app are built on the engine. It supersedes the module map and the flow line above. The Criteo and GA4 replays (30 days) give the same scorecards before and after, and the test goldens are unchanged.

| Module | Owns |
|---|---|
| `engine/__init__.py` | Re-exports only: `__all__` is the public surface |
| `engine/_capability.py` | `DataProfile`, `profile`, `Requirement` and its constructors, the `Analysis` protocol, `Capability`, `detect`, `Z80` |
| `engine/_analyses.py` | `ANALYSES`, the one list |
| `engine/_segments.py`, `_delay.py`, `_totals.py`, `_changes.py` | One analysis each, with its private maths. `_delay.py` also owns `horizon_name` and the delay curve |
| `engine/_ingest.py` | `prepare_upload`, `commit_upload`, `ingest_rows`, `UploadBlocked` |
| `engine/_run.py` | `run`, `capabilities`, `track_record`, `decide`, `replay`, `_recommend` |
| `engine/_explain.py`, `_words.py` | `explain` and the step and flag templates; how numbers read |
| `engine/_brief.py`, `_change_report.py` | `brief`, `follow_ups`, `brief_lines`; `changes` and the change sentences |

- **One module per analysis, not an analyses subpackage.** Adding an analysis is a new module and one line in `_analyses.py` (plus its step templates in `_explain.py`, and an export if callers build it). A subpackage would add a level and the same two edits. The import-boundary test still holds: nothing outside the package imports a private module. `_capability.py` is separate from `_analyses.py` because the analyses import the protocol and the list imports the analyses.
- **`__init__.py` re-exports and holds no functions.** The public functions alone came to about 700 lines, so they live in modules by what they do. The brief's and change detection's public functions sit beside their logic. Change detection's sentences and `changes` moved to `_change_report.py`, so `_changes.py` is the analysis only.
- **One delay curve.** `_pooled_share_by_age` (segment ranking) and `DelayForecast` now both use `_matured` and `_pooled_share`. The two were already numerically identical: on every day of the 30-day Criteo and GA4 replays, at horizons 7 and 30, the old ranking curve and the forecast's pooled curve agree bit for bit. The ranking keeps its floor of 100 conversions at the horizon.
- **The replay scripts share `scripts/replay_common.py`**: the `--ranking` and `--totals` options, the scratch warehouse, the day loop, the scorecard rows and the result file. Each script keeps its own options, data loading and table.
- **Not done.** `_ledger.py` is still about 780 lines; splitting it would give the SQL two owners, which the design rules out. The replay scorecards differ from run to run in the last digit of some floats, before and after this change alike, so "identical" above means equal to 12 significant digits.

### Honest ranges (24 Nov 2026)

Evidence is in `docs/findings/2026-11-ranges.md`. These supersede the notes above where they conflict.

- **`segment_ranking@4`.** The next-week range measures drift as a forecast reaches (the window's last week against the days before) and counts a cell's noise beyond binomial, from its alternate days. A forecast on clicks or spend resolves the day after its week; only conversions wait `immature_days`. Criteo click-rate coverage: 70.4% to 80.3%.
- **`change@2`.** The next-window range counts both windows' Poisson noise and a spread that holds 80% of past window-to-window moves, per size band, learned from every window known on the day. Criteo coverage: 63.6% to 77.5%.
- **Open after this round.** GA4 change ranges (63.8% corrected): calibration narrows them ahead of a seasonal turn. Bands under one expected event cannot reach 80%. The window's own ranking interval does not carry the noise factor yet.

### Long real data and the calibration floor (25 Nov 2026)

Evidence is in `docs/findings/2026-11-ga360-replay.md`, `2026-11-conjura-replay.md` and `2026-11-calibration-floor.md`. These supersede the notes above where they conflict.

- **Two sources.** `ga360_sample` (BigQuery, one Parquet per day, 366 days) and `conjura_mmm` (Figshare, MD5-checked, 2019 to 2024). Conjura's purchases are per brand, never split across channels, and its numbers are final when published.
- **A count's floor applies only when its target overlaps the days already observed.** `correct()` used `naive` as a floor for every count. That holds for a day still collecting late conversions and is wrong for change detection's next window, whose `naive` is this window's count. The floor pinned those ranges at the point on data that arrives complete. Coverage after calibration: Conjura 40.5% to 79.7%, GA360 61.8% to 79.1%, GA4 63.8% to 71.8%. Criteo's delay forecasts and totals are unchanged. This supersedes the earlier explanation of GA4's drop as calibration fitted on calm weeks; that explains part of it, the floor the rest.
- **Open after this round.** Corrected count lower ends sit a fraction above a whole count, so an outcome equal to it misses; rounding them down alone over-widens (Criteo delay forecasts 82% to 96.5%), so raw and corrected ranges need one rule. The holiday weeks break the raw forecast (2.65 times the actual on GA360; rerun 6 Dec: 2.8 to 2.95, see `2026-12-ga360-rerun.md`). When every day is uploaded once, the delay forecast and totals refuse to run instead of saying the source reports final numbers.

### Holiday weeks in the next-window forecast (5 Dec 2026)

Evidence is in `docs/findings/2026-12-holiday-forecast.md`. These supersede the notes above where they conflict.

- **`change@3`.** When the forecast window overlaps 15 November to 7 January and the campaign has every day of the same two windows 364 days earlier (at least 20 conversions in them), the next-window point is this window's count moved by last year's ratio, and the range adds that ratio's Poisson noise. Outside those dates the forecast is unchanged, bit for bit.
- **A holiday week without a prior year keeps today's level** and carries `Flag.NO_SEASON_PRECEDENT`. No level is guessed and no width is added: no dataset in hand gives a holiday spread that transfers.
- **No new calibration stratum.** Holiday forecasts, moved or not, stay in the call strata (`shift`, `steady`, `too_early`). A stratum for unmoved holiday forecasts learned its widening from calm early-season weeks and lost 10 points of holiday coverage on GA4. A stratum for moved ones gained 0.3 points on Conjura's holiday weeks and cost 0.5 points on the rest; neither is worth a stratum.
- **The season dates are a calendar constant** (`SEASON_FROM`, `SEASON_TO` in `_changes.py`), chosen on Conjura's 2020 and 2021 seasons. A data-only gate (apply last year's move when the whole book moved) did worse on the held-out seasons. The constant fits retail calendars where Black Friday and Christmas fall in that span; a business with another peak (Lunar New Year, Diwali, a fiscal year end) gets no seasonal move from it.
- **Open after this round.** A campaign's first December is unchanged: GA4's Christmas-week forecast is still 3.25 times the actual (3.27 corrected, 3.12 raw, on the 12 Dec rerun of the current engine, `2026-12-holiday-forecast.md`), and GA360, rerun on 6 Dec (`2026-12-ga360-rerun.md`), is the same: 2.8 to 2.95 times the actual in the week of 19 December, 413 forecasts flagged, holiday-window coverage 68.0% against 82.1% elsewhere. Conjura's holiday coverage is 77.0%, 81.4% where a prior year exists. The range does not yet count how much the seasonal move varies between years.

### Final numbers (6 Dec 2026)

Evidence is in `docs/findings/2026-12-final-numbers.md`. This supersedes the notes above on final numbers where they conflict.

- **`delay_forecast@3`, `campaign_total@2`.** A platform whose uploaded-again dates, with a version at least `horizon` days after delivery and 200+ conversions in the first version, show no cell moved between the first and latest version, is final. Its delay forecasts and totals are exact (low = point = high), carry `Flag.FINAL` in place of `immature`, and are logged under strata ending `,final`. The engine decides this on every run from the ledger and stores nothing.
- **A single upload is not called final.** It cannot be told from "not uploaded again yet". The requirement now says so and names the next step, uploading the same dates again after the horizon. A declared flag (source or upload) was rejected for now because it can claim finality the engine has not seen.
- **Earlier notes.** "When every day is uploaded once, the delay forecast and totals refuse to run instead of saying the source reports final numbers" is resolved for restated data and reworded for single uploads. "They quietly learn a curve of exactly 1" no longer holds for final platforms.
- **Open.** Segment ranking and change detection still say "recent days are still missing late conversions" on final data.
### Count ranges read as whole counts (6 Dec 2026)

Evidence is in `docs/findings/2026-12-whole-number-ranges.md`. These supersede the notes above where they conflict.

- **A count range is a range of whole numbers.** `Interval.whole()` rounds the lower end down and the upper end up. The raw range of a scored count forecast is logged that way, `correct()` returns one, and calibration fits an outcome against the edge of its whole-number cell. An outcome equal to the count already seen is inside the range, and raw and corrected follow one rule. This resolves the "Open after this round" item in the 25 Nov calibration-floor note (corrected lower ends a fraction above a whole count).
- **Scorecard coverage of counts is whole-number coverage.** Criteo delay forecasts read 94.2% as whole counts before and 90.5% after; GA4 96.7% to 90.4% (rerun on 12 Dec on the current engine: 84.8%, `2026-12-whole-number-ranges.md`). The scorecard no longer reports 81.2% and 80.3% for ranges that covered 94% to 97% when read as counts. Ranges one conversion wide cannot go below about 94% to 97%, so nominal 80% is reached only for wide ranges.
- **Versions.** `delay_forecast@3`, `campaign_total@2`, `change@4`. Rate and cost-per-conversion ranges are untouched, except that a total's cost per conversion moves with the day forecasts it is built from (Criteo 75.2% to 74.9%).
- **Change detection was replayed afterwards** (see the reconciliation note below): coverage as whole counts moves 0.5 to 0.6 points down on Conjura and not at all on GA4.

## Open questions and risks

- Should the default horizon be 7 days? The findings say a quarter of Criteo conversions arrive after a week. A 7-day horizon forecasts "conversions by day 7", not the true final count. Should the insight say "by day 7" or should the horizon be 14 or 30 with a shorter replay?
- Is `known_at` at day grain enough? Two uploads on the same day tie-break on load time. Hourly re-exports would need a timestamp.
- Should segment rankings also be logged as predictions (next window's rate per cell) so they are scored? The types allow it. It was left out because recent rates are biased down by late conversions until the delay curve is applied to them.
- Should a WARN from `check_snapshot` such as `cut_mismatch` (a device file that does not add up to the totals file) block the ranking on that cut, or only add a caveat?
- Does the person ever need to correct `known_at` after a mistaken upload? There is no delete today. A tombstone row would fit the ledger. An in-place edit would not.
- Risk: the outcome rule uses the first upload on or after `resolves_on`. If that upload is partial for the target window the outcome is too low. The sketch requires the upload to cover the target's dates for that platform, account and breakdown. Is that strict enough for Meta exports filtered to one campaign?
- Risk: the existing `stg_upload_delivery` view and its tests key on names. Moving to `coalesce(id, name)` changes results for exports where an ad was renamed.

## Next implementation step

Add `breakdown`, `segment`, `known_at` and `upload_id` to the mapped frame and build `_ledger.ensure_schema` with `Snapshot.cells` and `Snapshot.restatements`, tested by uploading one cell three times and reading it back as of three dates.

## Moved from code (27 Nov 2026)

Code carries no comments now (README, "No comments in code"). These facts were comments in the engine and are recorded here:

- `DIMENSIONS` is the one list of dimension names. Mapping YAMLs alias headers onto it, and a file may add its own dimensions with an `x_` prefix (Criteo's anonymised `x_cat6`), treated as context. `hour` is a dimension, not a grain: the date column stays daily.
- `Commitment.events` is None only on forecasts logged before sizes were recorded; the `events` column was added to existing ledgers with `ADD COLUMN IF NOT EXISTS`.
- Delivery rows loaded before the engine existed have NULL breakdown, segment and `known_at`, and read as the total cut known on their load date.
- `engine.score_memo` is a memo, not a fact: deleting it changes no answer. An outcome resolved on day R reads only uploads known by R, so a memo row is keyed by a digest of those uploads and the cut it was read from; a backdated upload or a new cut changes the key, and the old row is never matched again. A resolved outcome is a count's sum over days and cells, or a rate's ratio of sums.
- Cost per conversion is ranked as conversions per unit of spend and shown inverted. Spend is counted in units that buy 1e-6 conversions at the cut's pooled rate, so the Beta is, to rounding, the Gamma. A week with no conversion is never scored for it, so a segment's cost forecast puts its conversion range at no fewer than one real conversion: its cost range reaches at most the whole week's spend. Until 5 Dec 2026 that floor was one conversion in the noise-adjusted count, which is `dispersion` real ones, and it cut the top of the cost range short on noisy, nearly empty segments. The Criteo replay (`--ranking metric=cpa`, 5,664 scored forecasts) is identical before and after the fix, because the floor never binds on a segment with the 40 conversions cost ranking needs.
- Counts `dispersion` times noisier than binomial carry the information of that many times fewer independent trials, so the segment forecast divides the posterior's a and b, and the week's trials, by `dispersion`.
- Change detection logs no next-window forecast when `lag_days > 0` (the next window is already partly known) or when a window holds a day the engine cannot forecast (it has no level).

### Ranking noise (6 Dec 2026)

Evidence is in `docs/findings/2026-12-ranking-noise.md`. This supersedes the "does not carry the noise factor yet" line above.

- **`segment_ranking@5`.** The window's own interval counts a cell's noise beyond binomial exactly as the next-week range does: both read the posterior with its counts divided by `dispersion` (`_discounted`). The point is unchanged, so ranks and pairs are unchanged. On Criteo, 7,803 leader calls fall to 7,083 (10.2% fewer, none new); the calls that remain hold in the next real week on 86.3% of cases against 85.4% before, and the removed ones on 76.9%.
- **Open.** GA4 has too few calls (46) to test this. The window range has no step saying it was widened for noise.

### The three engine fixes together (6 Dec 2026)

Evidence is in `docs/findings/2026-12-whole-number-ranges.md`, `2026-12-final-numbers.md` and `2026-12-ranking-noise.md`. Where the three notes above overlap, this note is the rule.

- **One owner for each range.** A count range is made whole in one place, `Interval.whole()`, at the estimate boundary and at the output of `correct()`. A campaign total builds its cost-per-conversion range from the whole-number count range, not from the continuous one, so spend divided by the count range's high end is exactly the cost range's low end. Segment cost ranges come from rates, not counts, and are not whole.
- **A final number is exempt.** A range with low = point = high (`Flag.FINAL`) is a known count, not a forecast. `correct()` returns it unchanged, so calibration neither shifts the point nor leaves the 1e-7 residue the final-numbers round reported, and `whole()` never turns that residue into a full step. Final calls stay in their own `,final` strata.
- **Ranking is separate.** `segment_ranking@5` forecasts rates and its window interval is a rate range: it is untouched by the whole-number rule and by the final-number rule.
- **Versions.** `delay_forecast@3`, `campaign_total@2`, `change@4`, `segment_ranking@5`. One bump per analysis relative to main (`change` was 3). The three branches each bumped from the same base, so no number is skipped.
- **Numbers on the combined head, replayed once.** Criteo 30 days: delay forecasts cover 90.5% (whole counts, 93,349), campaign totals 82.1% (11,445), cost per conversion in the totals 81.5% (11,061; 74.9% before the totals' cost range was built from whole counts), segment ranking click rate 80.3%, leader calls 7,083. GA4 92 upload days: delay 90.4%, totals 79.5% (rerun on 12 Dec on the current engine and fixed loader: delay 84.8%, totals 75.6% over 390 totals, which leaves out the 54 `short_history` totals; all 444 pooled cover 78.4%). Conjura change detection, whole coverage 80.4% overall and 76.6% in holiday weeks, against 81.0% and 77.2% on main.
- **Open.** The cost-per-conversion total now covers a little above nominal on Criteo because its range inherits the one-step snap of the count range. A calibration fitted on the cost range itself has not been tried.

### The ledger is its own file (6 Dec 2026)

The `engine.*` tables and `raw.upload_delivery` moved out of `warehouse.duckdb` into `data/ledger.duckdb`, opened with `adperf.ledger.connect_ledger`. `warehouse.init_warehouse` no longer runs the ledger DDL, so no research command writes it and no product command opens the warehouse.

- **Why.** The coming service holds the product file read-write for its lifetime. DuckDB refuses every other open of a held file, read-only too (measured), so sharing one file with the 10 GB research warehouse would make `fetch`, `load`, `build` and `query` wait for the service.
- **Shape chosen.** A `Settings.ledger` path and `connect_ledger()` beside `connect()`. The alternative, `connect(kind)`, makes every caller name a kind and keeps one function that must know both files. Each command now knows one connect function.
- **Read-only commands.** They still call `ensure_schema`, now on the ledger only. Removing that DDL from the read views is the service's first unit.
- **Migration.** `connect_ledger()` with no explicit path, no ledger file and a warehouse file copies the six tables over `ATTACH ... (READ_ONLY)` into `ledger.duckdb.partial` and renames it. The warehouse's copy stays. The upload store's rows are copied whole, including any rows that `load upload_csv` put in the warehouse's own table, so `engine.observations` is the same on both sides of the move.
- **Replay scripts.** `scripts/replay_common.py` and `scripts/changes.py` build their scratch files with `connect_ledger(path)`, since a replay file holds only a ledger.
- **Checked on real data.** A copy of `data/replay.duckdb` (1,028,506 upload rows, 212,427 estimates) as an old-style warehouse. After the move, `brief`, `capabilities`, `changes`, `track-record`, `run`, `explain`, `ingest upload` (twice) and the `--json` forms printed byte-identical stdout to the pre-split code on the same data. The warehouse file was not modified.

### The answer cache (6 Dec 2026)

`engine.answer_run`, `answer_track_record`, `answer_capabilities`, `answer_brief` and `answer_changes` return the contract envelope for a question, from `engine.answers` in the ledger when nothing they read has changed, and compute and store it otherwise. The script commands call them. `engine.run`, `brief`, `changes` and the `*_view` builders are unchanged and always compute.

- **Revision from rows.** Upload rows and upload list, logged estimates (scoped to the analyses and the `as_of` the answer reads), and decisions. Nothing is bumped by hand, so a new writer cannot forget it.
- **Key.** Also the command, `as_of`, parameters, analysis keys, engine and contract versions and a hash of the engine and contract sources. A version bump, or a code change, is a miss.
- **`run` and verdicts.** `run` logs estimates, so its answer is stored under the revision read after the compute with `newly_logged` zero. Verdicts are read from the decisions at every call, so a decision does not recompute it. `brief` is keyed on the decisions.
- **Same history, once.** A `Snapshot` keeps each `restatements` result it has read for the rest of the run, which halves those four queries.
- Numbers, limits and what is not claimed: `docs/findings/2026-12-answer-cache.md`.

### Calibration after the snap (6 Dec 2026)

Evidence is in `docs/findings/2026-12-calibration-after-snap.md`. This supersedes the notes above where they conflict.

- **One rule for raw and corrected ranges.** Calibration fits the bias on the real outcome and the width on the whole-number cell edge taken toward the corrected point (`bias * point`). Fitting both on the edge toward the raw point erased the bias on counts of 2 to 5 (7-day age-0 factor 0.999, now 0.930 on GA360). This resolves the "raw and corrected ranges need one rule" and "bias fit lost" items.
- **Versions.** `delay_forecast@4`, `campaign_total@3`, `change@5`.
- **Lattice limit.** With width forced to zero, 44 of 60 GA360 30-day strata, 11 of 14 GA360 7-day strata and 6 of 14 Criteo 7-day strata stay above 85%. Judge those against their lattice floor, not 85%.
- **Bias is the total ratio.** A count stratum's bias is `exp(w * ln(sum of outcomes / sum of raw points))`, `w = n / (n + 30)`. The mean of log ratios sat low on skewed small counts and made GA360 campaign totals worse than raw (6.9% against 6.1%). Now 6.13% against 6.14%, sum ratio 0.988 (raw 0.983). Criteo 7-day sum ratio 0.990 to 0.999.
- **Open.** The size factor is fitted across all ages of an analysis, so settled strata at the 0.05 width floor pull it down and age 0 loses coverage (GA360 30-day age 0 73.0%). Fitting it per stratum raises age-0 coverage on both datasets but cuts the strata in band (GA360 30-day 8 to 1); not shipped, see the findings note. Corrected is worse than raw on Criteo age 4, Criteo nothing-seen and short-history totals, and in 7 of 12 GA360 months for totals. All-zero nothing-seen strata got their bias from the 1e-9 floor; fixed in `docs/findings/2026-12-calibration-zero-stratum.md`. The GA360 change bands 5 to 25 (72.9%) and the shift group (73.9%) are under 75%. The corrected forecast still loses to "seen so far" at 7-day ages 3 to 6.

### Calibration bias on all-zero strata (6 Dec 2026)

Evidence is in `docs/findings/2026-12-calibration-zero-stratum.md`.

- **Smoothed total ratio.** The bias is `exp(w * ln((sum of outcomes + 1) / (sum of raw points + 1)))`. The old 1e-9 floor gave nothing-seen strata a bias down to 1.75e-9 on GA360 (3,408 estimates below 0.01, in 26 strata). The range is now 0.174 to 3.00 there; `age=29d,none_seen` still has 58 estimates above 2.9. Criteo nothing-seen moves too (0.888 to 1.547 becomes 0.889 to 1.534; 147 estimates change bias by over 1%). Seen strata, campaign totals and change detection get tiny bias changes (largest 1.1e-3 on GA360, 2.8e-3 on Criteo cost-per-conversion totals) and a handful of whole-number range flips (GA360 totals 0, change 2 and 6, seen delay 18; Criteo totals 69). Campaign-total error is unchanged: 6.13 against raw 6.14 on the conversions stratum, sum ratio 0.988. The pseudo-count of 1 is a count unit, so for cost per conversion it over-smooths below a cost of about 3 and is negligible above it (`docs/findings/2026-12-calibration-zero-stratum.md`).
- **Cost.** GA360 nothing-seen weighted error rises from 172.1% to 177.0% at 30 days and from 169.5% to 175.4% at 7 days (raw 229.3% and 214.9%), and the 30-day sum ratio goes from 1.017 to 1.081. Criteo nothing-seen stays worse than raw (122.0% against 117.7%) as before.
- **Versions.** `delay_forecast@5`, `campaign_total@4`, `change@6`, `segment_ranking@6`.

### The size factor of age 0 (8 Dec 2026)

Evidence is in `docs/findings/2026-12-size-factor-age-zero.md`.

- **Age 0 takes its own size factor.** `calibrate()` still fits one range multiplier per (analysis, size band) across all strata. For the `age=0d` stratum, with something seen, it also fits one per (analysis, stratum, size band) and uses `pooled + (own - pooled) * n / (n + 300)` (`NEWEST_SHRINK`). Settled strata at the 0.05 width floor no longer pull age 0's range down. Corrected age-0 coverage: GA360 7-day 79.9% to 82.2%, GA360 30-day 73.0% to 78.8%, Criteo 82.1% to 84.1%. No other stratum moves; error and sum ratio are identical.
- **Shapes tried and not kept.** No factor, a factor per stratum, per age band, per stratum shrunk toward the pooled factor, the pooled fit without floored strata, and the age-0 shapes that include nothing-seen strata. Each lifted age 0 above 85% or moved 4 to 10 in-band strata out of the band.
- **Versions.** `delay_forecast@6`. `campaign_total@4`, `change@6` and `segment_ranking@6` are unchanged: their strata never carry `age=0d`, and the replays show their ranges identical.
- **Open.** The change bands under 75% on GA360 (5 to 25 at 72.9%, shift group at 73.9%) are not size-factor cases and were not replayed.
