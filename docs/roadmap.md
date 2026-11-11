# Roadmap

Draft, 10 Nov 2026. Personal, non-commercial project. Research behind it: `docs/research/`.

## What the project is

This is a local-first lab for studying ad performance. One person runs it on a laptop. Data comes in through five routes, and each route is the best one for a different question:

| Route | What it is good for |
|---|---|
| 1. Public APIs (Meta Ad Library, Google BigQuery public tables, YouTube, e-Stat) | Creative metadata, political ad spend, EU reference data |
| 2. Public datasets (Criteo, Teads, KuaiRec, uplift sets, Avazu/Taobao) | CTR, conversion delay, incrementality and watch-time models at scale |
| 3. Polite scraping (Google Ads Transparency Center, Meta Ad Library UI) | Japanese and SEA commercial creatives, which no API returns |
| 4a. Connected accounts and uploads (Google Ads, Meta, AdMob, CSV exports, Takeout) | Real delivery, cost and conversion numbers |
| 4b. Self-generated (video player, extension, toy game, surveys) | Skip timing, dwell, and rewarded-ad value exchange, which nobody publishes |

The two questions the project can answer better than any commercial tool are:

1. How do players in Japan and Southeast Asia trade ad time for in-game rewards, and how does that change with reward size?
2. How does skip and dwell behaviour in a controlled player compare with the large public watch-time baselines?

Both depend on recruiting people, so consent and deletion are built before any dashboard.

## Phases

Phases 2, 3 and 4 depend only on Phase 1 and can run in parallel. Phase 5 needs the collector from Phase 4. Phase 6 pulls from all of them.

### Phase 1: Data foundation (in progress)

Goal: one command takes a dataset or an uploaded CSV to a queryable table, with lineage.

- DuckDB warehouse with `raw`, `staging` and `marts` schemas and a load log keyed on file checksum
- Polite HTTP client: per-host rate limit, robots.txt check, response cache, hard stop on 403/429
- Source registry and loaders: Avazu x1, Taobao Ad x1, Hillstrom/Lenta/X5/MegaFon, KuaiRec, LAMBDA, Criteo Attribution, GA4 sample
- CSV upload path that maps Google Ads, Meta and TikTok exports (English and Japanese headers) into `marts.fct_ad_delivery_daily`
- Baselines: hashed logistic-regression CTR on Avazu/Taobao, two-model and S-learner uplift with a Qini coefficient

Exit: on your machine, `adperf fetch` + `load` + `build` works for at least Avazu, Hillstrom and one real Meta or Google Ads export, and the tests pass.

### Phase 2: Public APIs and the creative library

Goal: a daily-updated library of ad creatives across EU, Japan and SEA.

- Meta `ads_archive` client: EU commercial ads as the reference set, political ads for Japan and SEA. Needs a Meta developer app and identity confirmation, which takes days, so apply now.
- BigQuery exports to Parquet: `google_ads_transparency_center` (EEA, Turkey) and `google_political_ads`.
- Google Ads Transparency Center collector for JP and SEA regions under `docs/scraping-policy.md`. Write our own collector, and use the SerpApi free tier (250 searches a month) for spot checks. No paid scraping service.
- YouTube Data API stats for ad videos that are public.
- `dim_creative` (hash of text and media) and `fct_library_sighting` (creative × source × region × snapshot date). Daily snapshots, because non-political ads drop out of the Meta library once they stop running.
- Creative features: language, length, CTA, faces present (as a flag only), with an LLM or CLIP tagger behind an interface.

Exit: 30 consecutive days of snapshots for 3 regions with no policy stop events, enough to measure how long Japanese and SEA ads run by advertiser category.

### Phase 3: Connected accounts and uploads

Goal: anyone you trust can hand you their ad data in under five minutes, and take it back.

- People registry with a consent record per person and source, plus `adperf forget <person>`, which removes raw files, staging rows and derived rows.
- OAuth tokens stored in the OS keyring, never in the repo or the warehouse.
- Google Ads connector on an Explorer developer token. Meta Insights connector in development mode, with each friend added as an app tester. AdMob connector for your own apps.
- Parsers for Takeout `MyActivity.json`, the Meta DYI archive, A8.net downloads and Amazon console reports. Unknown files go to quarantine with their headers kept.
- Restatement windows: each pull re-fetches the trailing 7 days (TikTok spend can lag 48 hours).
- Adopt `dbt-duckdb` and remap Fivetran's `dbt_ad_reporting` staging models onto our raw tables.

Exit: you plus at least two other people connected, a `forget` run that verifiably leaves zero rows, and spend that matches each platform console within 1%.

### Phase 4: Self-generated attention data

Goal: per-impression skip and dwell data from people who opted in.

- Event collector: a small FastAPI service that writes JSONL per day. The event envelope comes from the research report (`event_id`, `source`, `user_key`, `consent`, `age_gate`, `ab_assignments`, VAST event names).
- Video player experiment using the Google IMA HTML5 SDK with Google's sample skippable tags. It logs start, quartiles, skip time and completion, and randomizes creative order.
- Browser extension (MV3, content scripts only) that logs the ads you see on YouTube and Facebook: advertiser, text hash, landing domain, feed position, dwell. Start with your own browser only.
- Consent screen and a data deletion request flow before anyone else uses either tool.

Exit: 100+ consented sessions in the player, and a first comparison of the skip-time distribution against Teads `seconds_played` and KuaiRec `watch_ratio`.

### Phase 5: Toy game with rewarded ads

Goal: the rewarded-ad funnel dataset nobody publishes.

- A small web game (Phaser or Godot web export) for itch.io, marked 18+ to stay out of COPPA and APPI under-16 rules.
- Reward events: `reward_offer_shown`, `accepted`, `declined`, `granted`, `consumed`, all joined on `offer_id` and `ad_instance_id`.
- Randomized reward-size arms (at least 3), assigned per player and logged in `fct_experiment_assignment`.
- Real ad fill through your own AdMob or AppLovin account, if you want revenue numbers. Test ads produce events but no money.
- Sample size: 356 players per arm detects a 30% vs 40% opt-in difference. Recruit across Japan and SEA, and tag region.

Exit: one complete reward-size experiment with a pre-registered analysis, plus opt-in, completion and grant rates by region.

### Phase 6: Modelling and reporting

Runs on whatever data exists by then. Each item starts once its input is ready.

- Delayed-feedback conversion model on the Criteo conversion log (exponential against Weibull)
- Uplift segments with Qini on Criteo Uplift v2 and Hillstrom
- Spike-plus-tail watch-time model fitted on Teads, then checked against our player data
- Bayesian dose-response for reward size versus opt-in
- MMM with PyMC-Marketing on connected-account history (needs Python 3.12 or later, so use a separate environment)
- A small local dashboard (Evidence or Streamlit) that labels every observational result as observational

## Cost: free by default

Nothing in Phases 1 to 3 costs money. Where a paid option exists, the free one is the default and the paid one is a fallback.

| Need | Free default | Paid option, only if the free one falls short |
|---|---|---|
| Storage and compute | DuckDB and Parquet on your laptop | None needed |
| Public datasets | Hugging Face, Criteo, scikit-uplift downloads | None |
| BigQuery public tables | BigQuery sandbox (no card), export once to Parquet | Pay-as-you-go beyond the free monthly quota |
| Ad library creatives (JP, SEA) | Our own polite collector, plus SerpApi's free 250 searches a month | SerpApi paid plan, Apify actors ($0.90 to $5 per 1,000 ads) |
| Meta, YouTube, Google Ads, AdMob, e-Stat APIs | Free with an account | None |
| Real delivery and conversion data | Exports and connected accounts from you and friends | Running your own small campaigns |
| Creative tagging | Local open models (CLIP, a small local LLM) | Hosted LLM API |
| MMM compute | PyMC-Marketing on CPU, or a free Colab GPU for Meridian | Paid GPU |
| Event collector hosting | Run locally, or a free tier (Cloudflare Workers, Fly.io) | Small VPS |
| Experiment participants | Friends, itch.io players, hobby communities | Prolific (a few hundred pounds per study) |
| Game distribution | Web build on itch.io | Google Play ($25 once) or Apple ($99 a year) |

The free defaults cost time and sample quality instead. Our own collector needs upkeep when a site changes, and unpaid volunteers arrive slowly and are not a representative sample. Treat Prolific as the one paid item worth reconsidering, and only when Phase 4 or 5 needs a sample you cannot recruit.

## Do these now (long lead times)

| Item | Why now |
|---|---|
| Meta developer app, plus identity confirmation for the Ad Library API | Confirmation takes days and tokens expire every 60 days |
| Google Cloud project with the BigQuery sandbox | Free; needed for the GA4 sample and the transparency tables |
| Google Ads manager account and an Explorer developer token | Auto-approvable; Phase 3 depends on it |
| YouTube Data API key, e-Stat appId, SerpApi free key, Hugging Face account | All free, all quick |
| Read your employment and IP terms | Before you apply for the Amazon Ads API or use anything work-adjacent |

## Out of scope

Spend or performance for other advertisers' commercial ads outside the EU, any official API for Japanese commercial ads, LY/LINE/Kakao/Naver APIs (they need a company contract), scraping LinkedIn (its terms forbid it), and anything that requires getting past a login, a CAPTCHA or a bot challenge.

## Parked product ideas

Agreed in discussion on 11 Nov 2026, to place when the roadmap is rewritten around the
product flow (data in, map, check, detect capabilities, model, explain, recommend,
self-correct).

- **LLM-assisted data cleaning.** The user connects their own LLM API key, and the app
  uses it to turn messy files into the common schema: guess column meanings, propose
  mappings, normalise labels and dates. It suggests and the user confirms; confirmed
  mappings are saved so the same format never needs the LLM again. The key stays with the
  user, so cost and data privacy are theirs to control.
