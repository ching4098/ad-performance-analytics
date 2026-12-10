# Data sources

What Phase 1 can fetch, what each dataset is good for, and the terms it comes with. Sizes
are approximate. "Verify" marks things not yet confirmed against the live source; check
them on first download.

Capabilities: **D** delivery and cost, **C** conversion and attribution, **A** attention and
skip, **S** audience segmentation, **R** rewarded ads in games, **I** competitive and
creative intelligence.

| Source | Dataset | Size | Licence | Caps | Raw table(s) | Use |
|---|---|---|---|---|---|---|
| `hf_reczoo` | Avazu_x1 (reczoo/Avazu_x1 on HF) | ~40M rows, `label` + `feat_1..feat_22` | Kaggle competition data, research use (verify) | D | `raw.reczoo_avazu_x1` | Mobile ad CTR benchmark |
| `hf_reczoo` | TaobaoAd_x1 (reczoo/TaobaoAd_x1) | ~25M rows, label `clk`, user profile + `^`-separated behaviour history | Alibaba Tianchi, research use (verify) | D, S | `raw.reczoo_taobaoad_x1` | Display ad CTR with user segments |
| `sklift_uplift` | Hillstrom MineThatData e-mail test | 64k customers, 2 e-mail arms + control | Published free by Kevin Hillstrom; no formal licence | C, S | `raw.uplift_hillstrom` | Uplift, multi-arm, visit/conversion/spend |
| `sklift_uplift` | Lenta SMS campaign | ~690k customers | Released via scikit-uplift, terms unclear (verify) | C, S | `raw.uplift_lenta` | Uplift with demographics |
| `sklift_uplift` | X5 RetailHero | 200k train clients; purchases ~45M rows (off by default) | Competition data (verify) | C, S | `raw.uplift_x5_train`, `raw.uplift_x5_clients` | Uplift with purchase history |
| `kuairec` | KuaiRec (mirror valeriol29/KuaiRec) | big matrix ~12.5M views, small matrix ~4.7M (fully observed) | CC BY-SA 4.0 | A, S | `raw.kuairec` | Watch ratio and play duration per view |
| `lambda_memorability` | LAMBDA (behavior-in-the-wild/LAMBDA) | ~2.2k ads, 1,749 participants, 276 brands; about 2.5 MB of tables (the videos, ~11 GB, are not fetched) | CC BY-NC 4.0 (dataset card, checked 5 Dec 2026) | A, I | `raw.lambda_memorability` | Long-term ad recall vs creative features |
| `criteo_attribution` | Criteo Attribution Modeling for Bidding | ~16M impressions over 30 days | CC BY-NC-SA 4.0 | C, D | `raw.criteo_attribution` | Multi-touch attribution, cost per impression |
| `ga4_sample` | GA4 obfuscated sample e-commerce (BigQuery) | 92 days, 2020-11-01 to 2021-01-31 | Google public dataset terms (verify) | C, S | `raw.ga4_events` | Sessions, traffic source, purchases |
| `ga360_sample` | GA360 obfuscated sample, Google Merchandise Store (BigQuery) | 366 days, 2016-08-01 to 2017-08-01; 903,653 sessions, 714,167 visitors, 12,115 transactions | Google public dataset terms (verify) | C, S | `raw.ga360_sessions` | Sessions with channel, traffic source, device, transactions and revenue; no cost |
| `conjura_mmm` | Conjura multi-region MMM dataset (Figshare 25314841, version 3) | 132,759 series-days, 143 series (93 brands by territory), 2019-07-21 to 2024-06-02, 36.7 MB CSV | CC BY 4.0 | D | `raw.conjura_mmm` (staging `stg_conjura_mmm_daily`, `stg_conjura_mmm_channel`) | Spend, clicks and impressions per paid channel and purchases per brand, daily over years. Collection system not named |
| `upworthy` | Upworthy Research Archive (Cornell; OSF node `jd64p`), exploratory and holdout packages | 22,666 packages in 4,873 tests (exploratory) and 22,600 in 4,871 (holdout), 2013-01-24 to 2015-04-29; 14 MB CSV each | CC BY 4.0 (about page, checked 5 Dec 2026) | I | `raw.upworthy_packages` (staging `stg_upworthy_packages`) | Randomised headline and image A/B tests: impressions and clicks per package. Editorial headlines on upworthy.com, not paid ads |
| `upload_csv` | Your Google Ads / Meta / TikTok / Amazon exports | yours | yours | D, C, A | `raw.upload_delivery` | Cross-platform daily delivery |

No Phase 1 source covers rewarded ads in games (R). That needs self-generated data or an
SDK partner and is planned for a later phase.

## Download routes

- **hf_reczoo**: `https://huggingface.co/datasets/reczoo/<ID>/resolve/main/<ID>.zip`, one zip
  per dataset holding train/valid/test CSVs. Features are loaded as text; staging casts the
  label (`label`, `click` or `clk`).
- **sklift_uplift**: scikit-uplift's `fetch_hillstrom`, `fetch_lenta`, `fetch_x5`
  (`pip install 'adperf[models]'`). MegaFon is left out on purpose: it is synthetic. They download from scikit-uplift's S3
  buckets into `data/cache/sklift`. `fetch_x5` always downloads the purchases file (several
  GB); we land it only with `-o x5_purchases=true`.
- **kuairec, lambda_memorability**: by default the Hugging Face datasets-server Parquet
  export (`https://datasets-server.huggingface.co/parquet?dataset=<repo>`), which needs no
  extra package. Very large datasets may be converted only partially; then use
  `-o route=tree`, which lists the repo (`/api/datasets/<repo>/tree/main`) and downloads the
  original CSV/TSV/Parquet files through `resolve/main`. Set `ADPERF_HF_TOKEN` for gated
  repos.
- **criteo_attribution**: Hugging Face mirror `criteo/criteo-attribution-dataset` (`criteo_attribution_dataset.tsv.gz`, about 650 MB). Criteo's old `go.criteo.net` zip link returned 404 in November 2026; override with `-o url=...` if you have another copy
  (verify: this is a redirect link and has moved before; override with `-o url=…`). The zip
  holds a gzipped TSV.
- **ga4_sample**: `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, one query
  per day with `maximum_bytes_billed` set to 2 GB. Setup: `pip install 'adperf[gcp]'`,
  `gcloud auth application-default login`, then `ADPERF_GCP_PROJECT=<your project>`.
  Nested `event_params` and `items` are kept as JSON strings.
- **ga360_sample**: `bigquery-public-data.google_analytics_sample.ga_sessions_*`, session
  columns only (no `hits`). Missing days are queried in runs of up to 31 days; each query is
  dry-run first and refused over 1 GB, which is also its `maximum_bytes_billed`. The full year
  took 12 queries, 112 MB scanned and 141 MB billed, inside the BigQuery sandbox. Each day lands
  as `ga360_sessions__YYYYMMDD.parquet`; a day landed in any dated directory is not queried
  again. Same setup as `ga4_sample`. `staging.stg_ga360_sessions` turns revenue micros into
  dollars and the `date` string into a date.

- **conjura_mmm**: Figshare public API. `GET https://api.figshare.com/v2/articles/25314841/versions/3` lists the files; `conjura_mmm_data.csv` and `conjura_mmm_data_dictionary.xlsx` download from their `download_url` (`ndownloader.figshare.com`). Each file is checked against the MD5 and size Figshare computed, and a mismatch removes it and fails the fetch. `-o version=N` pins another version. The dictionary lands beside the Parquet file. The record does not name the system that collected the numbers, so treat them as real with that caveat. Notes from the dictionary: purchases are web purchases per brand and territory, not per channel; channel spend is "all spend on this channel, regardless of its purpose"; "All Territories" rolls up the country series, and its money is in the brand's primary territory's currency; each series has at least 449 sequential days; discounts "are only available for completed purchases".

- **upworthy**: OSF public API, no login. `GET https://api.osf.io/v2/nodes/jd64p/files/osfstorage/` lists the node; the CSVs are in its `upworthy-archive-datasets` folder (`upworthy-archive-<set>-packages-*.csv`), downloaded from each entry's `links.download` (`https://osf.io/download/<id>/`: exploratory `3vqmp`, holdout `ynf3k`, undeployed `jgy7c`, confirmatory `vy8mj`). Each file is checked against the size and MD5 in the listing, and a mismatch removes it and fails the fetch. `-o sets=exploratory,holdout` is the default; `undeployed` is allowed. The confirmatory set (66.5 MB) is meant for researchers whose analysis plans were peer reviewed, so asking for it also needs `-o confirmatory=true`. Each set lands as `upworthy_packages__<set>.parquet` and loads into `raw.upworthy_packages` with the set in `_part`. `api.osf.io/robots.txt` disallows all crawling; the source reads the documented API in `api` mode, like the Figshare one.

## Attribution

CC BY and CC BY-SA datasets need credit wherever results are shown: Criteo AI Lab for the
attribution dataset (Diemert et al., 2017), and Gao et al. (2022) for KuaiRec. Anything
derived from the Criteo data must stay non-commercial and be shared under the same licence.

The Upworthy Research Archive is CC BY 4.0: "Cornell University is publishing the Upworthy Research Archive, all code in this repository, and documentation under a Creative Commons Attribution 4.0 International License" (https://upworthy.natematias.com/about-the-archive). Cite it as: Matias, J. N., Munger, K., Le Quere, M. A. and Ebersole, C. (2021). Scientific Data. https://doi.org/10.1038/s41597-021-00934-7

The Conjura MMM dataset is CC BY 4.0. Cite it as: Anderson, Anthony (2024). *Multi-Region Marketing Mix Modelling (MMM) Dataset for Several eCommerce Brands*. figshare. Dataset. https://doi.org/10.6084/m9.figshare.25314841.v3

## Column notes

These were comments in the source, staging SQL and mapping files. They live here now (see
"No comments in code" in the README).

- **Uploads**: built-in mappings cover Google Ads report downloads, Meta Ads Manager exports
  and TikTok Ads Manager custom reports (English and Japanese UI), and Amazon Ads console
  reports (Sponsored Products/Brands daily, and DSP). Within a mapping, an earlier alias for a
  column wins over a later one; `generic` holds the unified names plus every platform's
  aliases, merged at load time.
- **criteo_attribution**: `timestamp` and `conversion_timestamp` are seconds from the start
  of the 30-day window; `conversion_timestamp` is -1 when there was no conversion, and
  staging turns it into NULL. `scripts/derive_criteo.py` builds the daily files the Criteo
  replays read (`data/derived/criteo_{delivery,conversions}.parquet`):
  - A day is the timestamp divided by 86,400.
  - The segment (`x_cat6` in the replays) is one of the six most common `cat6` values, or
    `other`. That gives 7 values and 4,465 campaign × segment cells.
  - A conversion is a row with `attribution = 1`, counted on its click day and again by the
    day it arrived.

  This definition was rebuilt on 8 Dec 2026, because the original step was never committed.
  It reproduces the figures in `2026-11-segment-defaults.md`: over click days 0 to 27, 80.6%
  of cells hold under 40 day-7 conversions, and those cells hold 9.4% of conversions.
- **criteo_uplift**: v2.1 is randomised with 85% treated. `exposure` is whether a treated
  user actually saw an ad; it is post-treatment, so staging keeps it out of the features.
- **sklift_uplift**: Lenta's `group` is `test` or `control` and `response_att` is the
  target. X5 staging joins train rows to client attributes. In `fct_uplift`, treatment is 1
  for any treated arm, one row per unit and outcome.
- **kuairec**: `watch_ratio = play_duration / video_duration`; it can exceed 1 when a video is
  replayed.
- **open_bandit**: `_part` is `<policy>_<campaign>`, e.g. `random_women`. `position` 1 is
  left, 2 centre, 3 right. The user-item affinity columns differ per campaign, so only the
  shared columns are kept. The Thompson-sampling logs (`bts`) are ten times larger than the
  random ones; pass `-o policies=random,bts` to get both.
- **teads_watchtime**: one row per auction won; `seconds_played` is the label;
  `user_avg_seconds_played` is the viewer's past average, NULL for a first view.
- **conjura_mmm**: one row per series (a brand in one territory, or "All Territories") and
  day. Never sum across territories: "All Territories" already rolls up the country series.
  In the channel view, a channel the series did not use is NULL in the file and has no row; a
  zero stays 0. Each value is cast first, because a column empty throughout the file reads as
  text. `net_value` is merchandise value after discount (original price minus gross
  discount), before shipping, tax and returns, which the dataset does not carry.
- **upworthy**: one row per package (one headline, image and text combination shown in a
  test). Viewers were randomly assigned among the packages with the same
  `clickability_test_id` (staging `test_id`). The exploratory and holdout sets hold different
  tests (no `test_id` is in both, checked on the files), though 1,463 headline and image
  pairs appear in both sets in different tests. Raw columns are all text and fixed to one
  list: the unnamed first column becomes `package_index`, the undeployed set's `_id` becomes
  `package_id`, and a column a set lacks (`test_week` in undeployed) is NULL. Staging casts
  `created_at`/`updated_at` to TIMESTAMP (timezone unknown, per the archive), `impressions`
  and `clicks` to BIGINT, `significance` to DOUBLE, `first_place`/`winner` to BOOLEAN and
  `test_week` to INTEGER, renames `eyecatcher_id` to `image_id` (the image files are not in
  the archive), and adds `ctr` and `test_started_at`. `significance` is not a significance
  estimate, per the archive; do not use it as one. `randomization_risk` is TRUE when the
  test's earliest `created_at` falls on a date from 2013-06-25 to 2014-01-10, both days
  included. The archive's June 2024 update
  (https://upworthy.natematias.com/2024-06-upworthy-archive-update.html, linked from the
  about page) reports "systematic randomization problems in 22% of A/B tests" and says "We
  discourage confirmatory researchers from using experiments conducted between June 25, 2013
  and January 10 2014". It does not say whether the end days are included or which timestamp
  it means, so both days are included and the test's first package dates it. No test in the
  exploratory or holdout files has packages on both sides of either boundary, so a
  package-level rule would flag the same tests. The archive documents a `problem` flag for
  this, but the exploratory, holdout and undeployed CSVs on OSF do not carry it (headers
  checked 5 Dec 2026), hence the derived column. The rule flags
  1,050 of 4,873 exploratory tests (21.5%) and 1,059 of 4,871 holdout tests (21.7%). The
  update keeps those tests useful as a record of what Upworthy published, not for cause and
  effect.
- **lambda_memorability**: column layout confirmed on 2026-12-05 from
  `https://datasets-server.huggingface.co/info?dataset=behavior-in-the-wild/LAMBDA` and
  `first-rows` (config `default`, splits `train` and `test`). One config, `default`, with
  splits `train` (1,964 rows) and `test` (219 rows); the datasets-server Parquet export is
  complete (`partial: false`, about 2.5 MB). The ~11 GB is `LAMBDAVideos.zip`, which the
  loader skips. Raw columns: `video_id` int64, `recall_score` float64, `youtube_id` string,
  `ad_details` struct of strings `Audio`, `Brand`, `Duration`, `Orientation`, `Pace`,
  `Title` and `Scenes`, a list of structs of strings `Colors`, `Description`, `Emotions`,
  `Number`, `Photography Style`, `Tags`, `Text Shown`, `Tone`, `Visual Complexity`.
  `stg_lambda_memorability` keeps one row per ad: `video_id` BIGINT, `youtube_id`,
  `recall_score` DOUBLE (0 to 1), `title`, `brand`, `duration_text` and `duration_s` INTEGER
  (parsed from the `"<n> second"` form, the only form seen in the first rows), `orientation`,
  `pace`, `audio_text`, `scene_count` INTEGER, `scenes` (list of structs with
  `scene_number` INTEGER, `description`, `colors`, `emotions`, `photography_style`, `tags`,
  `text_shown`, `tone`, `visual_complexity`), `split` (`train`/`test`, from the landed
  file name) and `_source_file`. Empty strings become NULL. The dataset card declares
  CC BY-NC 4.0, so LAMBDA is for non-commercial research only.
- **ga4_sample / ga360_sample**: `gcloud auth login` alone does not create
  application-default credentials, and making them needs a browser; a borrowed gcloud token
  lasts about an hour.
