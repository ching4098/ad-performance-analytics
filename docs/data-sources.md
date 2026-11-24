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
| `lambda_memorability` | LAMBDA (behavior-in-the-wild/LAMBDA) | ~2.2k ads, 1,749 participants, 276 brands; ~11 GB on HF | MIT | A, I | `raw.lambda_memorability` | Long-term ad recall vs creative features |
| `criteo_attribution` | Criteo Attribution Modeling for Bidding | ~16M impressions over 30 days | CC BY-NC-SA 4.0 | C, D | `raw.criteo_attribution` | Multi-touch attribution, cost per impression |
| `ga4_sample` | GA4 obfuscated sample e-commerce (BigQuery) | 92 days, 2020-11-01 to 2021-01-31 | Google public dataset terms (verify) | C, S | `raw.ga4_events` | Sessions, traffic source, purchases |
| `ga360_sample` | GA360 obfuscated sample, Google Merchandise Store (BigQuery) | 366 days, 2016-08-01 to 2017-08-01; 903,653 sessions, 714,167 visitors, 12,115 transactions | Google public dataset terms (verify) | C, S | `raw.ga360_sessions` | Sessions with channel, traffic source, device, transactions and revenue; no cost |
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

## Attribution

CC BY and CC BY-SA datasets need credit wherever results are shown: Criteo AI Lab for the
attribution dataset (Diemert et al., 2017), and Gao et al. (2022) for KuaiRec. Anything
derived from the Criteo data must stay non-commercial and be shared under the same licence.
