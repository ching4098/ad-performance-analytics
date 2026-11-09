# Build on authorized and first-party ad data

Yes, the platform is feasible, but only in one shape. You can build a cross-platform ad analytics product whose data comes from customer-authorized platform connectors plus first-party event collection that you instrument yourself. Public datasets are good enough for a prototype and nothing more, and scraping or vendor feeds can only add competitive context. Every reporting API in the notes (Google, Meta, Amazon, TikTok, LINE, Yahoo! JAPAN, Kakao, the mediation networks) returns data only for accounts whose owner has granted access, and Meta's and Amazon's terms require each client's data to stay separate and be used only for that client ([Meta Platform Terms](https://developers.facebook.com/terms/dfc_platform_terms/); [Amazon Ads API License](https://advertising.amazon.com/API/docs/oas)). That rules out a "measure the whole market" product built on platform data. It leaves two things you can do: give an advertiser or publisher one place for their own cross-platform data, and collect the exposure-level signals the platforms do not expose (dwell, skip timing, rewarded-ad offer and grant events). Delivery and cost metrics are routine connector work. Attribution and MMM are well served by free open-source models. Attention, segment-level response and rewarded-ad value exchange are where public data and existing tools are thinnest, so the defensible part of the product is first-party collection and experiments. Japan is a good place to start because 88.7% of internet media cost is programmatic and sits behind APIs, but its local platforms want a contract from a Japanese company and their docs are partly Japanese-only. The amended APPI and the Telecommunications Business Act's external-transmission rule shape how you can ship a tag or SDK there.

Tags used throughout: **[secondary]** means a trade press, aggregator or law-firm summary rather than the primary document; **[vendor claim]** means self-reported by an interested party (often a competitor); **[unverified]** means the research notes flag the item as not confirmed. Budget and timeline figures marked **[estimate]** are my judgement, built from the sourced unit prices where possible.

## Six findings that set the design

**1. The access model is per-account OAuth everywhere, so the product is a customer-authorized aggregator.** Google Ads reports only on accounts the authenticated user can reach, and a tool serving outside customers needs Standard developer-token access, which involves a manual audit of about 10 business days against Google's Required Minimum Functionality ([Google Ads API access levels](https://developers.google.com/google-ads/api/docs/access-levels); [RMF](https://developers.google.com/google-ads/api/docs/api-policy/rmf)). Meta's Tech Provider terms require each client's Platform Data to be "maintained separately from that of other Clients" and forbid selling or licensing Platform Data ([Meta Platform Terms](https://developers.facebook.com/terms/dfc_platform_terms/)). Amazon's licence limits use to activity "by or on behalf of" the advertiser who authorized you, and only for creating, managing and reporting that advertiser's campaigns ([Amazon Ads API License](https://advertising.amazon.com/API/docs/oas)). None of the three documents expressly allows or bans pooled cross-client benchmarks or model training. The purpose-limitation language points against both, so treat those as needing written permission.

**2. Amazon's eligibility clause could block you outright.** Amazon limits Ads API access to companies that do not operate a significant ecommerce business, demand-side platform or ad network ([Amazon Ads API policy](https://advertising.amazon.com/resources/ad-policy/api)). If this platform is built inside a company that runs a marketplace or an ad network, check this clause before you plan any Amazon work. It also matters for an independent startup that later adds media buying.

**3. Platform history is short and shrinking, so snapshot daily from day one.** Meta stopped returning 7-day and 28-day view attribution windows on 12 January 2026. It now keeps unique-count and hourly breakdowns for 13 months and `frequency_value` for 6 months, while totals go back 37 months ([Meta developer blog](https://developers.facebook.com/blog/post/2025/10/16/ads-insights-api-metric-availability-updates/)). Amazon Sponsored Products reports reach back 95 days and Sponsored Brands and Display 60 days ([Intentwise](https://www.intentwise.com/blog/explained-how-long-does-amazon-keep-your-ad-reports)) [secondary]. Pinterest hourly data lasts 8 days ([Adverity](https://docs.adverity.com/guides/configuring-data-collection/historical-data-limitations.html)) [secondary]. On the publisher side, LevelPlay keeps impression-level revenue for 14 days and AppLovin for 45 ([LevelPlay ILR](https://docs.unity.com/grow/levelplay/platform/api/impression-level-revenue-server-side); [AppLovin](https://support.applovin.com/en/max/reporting-apis/user-level-ad-revenue-api)). Your own warehouse becomes the system of record, and that is part of what customers pay for.

**4. Free MMM engines have turned the model itself into a commodity.** Google Meridian (Apache-2.0), PyMC-Marketing (Apache-2.0) and Meta's Robyn (MIT) are all maintained and support calibration against experiments ([Meridian](https://github.com/google/meridian); [PyMC-Marketing](https://github.com/pymc-labs/pymc-marketing); [Robyn](https://github.com/facebookexperimental/Robyn)). Fivetran's Apache-2.0 `dbt_ad_reporting` package already defines a unified daily schema across 11 ad platforms ([fivetran/dbt_ad_reporting](https://github.com/fivetran/dbt_ad_reporting)). The hard parts are clean multi-year spend and outcome history, geo or experiment calibration, and connector upkeep.

**5. Observational attribution is often badly wrong, so experiments must be built in from the start.** Across 15 Facebook RCTs, Gordon et al. found that observational methods missed the experimental purchase lift by roughly 3x in half the studies, even with rich controls. In one study the RCT lift was 73% and the naive estimate 316% ([Gordon et al., Marketing Science 2019](https://www.kellogg.northwestern.edu/faculty/gordon_b/files/fb_comparison.pdf)). Ghost-ad designs make RCTs about an order of magnitude cheaper for the same precision; one retargeting test cost about $30,500 ([Johnson, Lewis, Nubbemeyer](https://conference.nber.org/conf_papers/f84173.pdf)). This applies to segment comparisons and rewarded-ad effects too. Vendor figures such as "rewarded-ad engagers are 4.5x more likely to purchase" come from self-selected users ([Unity](https://unity.com/blog/understanding-the-impact-of-rewarded-ads-on-iap-retention-and-engagement)) [vendor claim].

**6. The data gap sits at the exposure layer.** No verified public dataset covers rewarded-ad funnels, attention tied to outcomes, or recent Japan ad performance. No mediation API reports rewarded-ad opt-in rate, because the "offer shown" event lives inside the game ([AdMob API](https://developers.google.com/admob/api/v1/reference/rest/v1/accounts.networkReport/generate); [LevelPlay reports](https://docs.unity.com/grow/levelplay/platform/measurement/performance-reports)). Snowplow, Segment and VAST give you vocabulary for impressions, quartiles and skips, but none of them models reward offered, accepted and granted ([Snowplow media events](https://docs.snowplow.io/docs/events/ootb-data/media-events/); [Segment Video Spec](https://www.twilio.com/docs/segment/connections/spec/video)). In the notes' survey of the competitive set, every product keys off spend and orders and none treats exposure quality as a measurement input. That is the opening, though the notes call it an unconfirmed hypothesis.

## Feasibility matrix: what each capability can get from each source

Verdicts use four levels: **Yes** (documented and obtainable), **Partial** (obtainable with material gaps), **Paid** (licensed only), **No**. Cost refers to data access, not engineering.

### Overall verdict by capability

| Capability | Verdict | Best source | Main blocker |
|---|---|---|---|
| 1. Delivery and cost | Yes | Customer-authorized platform APIs | API churn, short lookbacks, per-platform breakdown limits |
| 2. Conversion, affiliate, attribution | Partial | Platform APIs + affiliate APIs + MMM/geo experiments | Platform self-attribution, iOS SKAN coarseness, Japan affiliate networks lack APIs |
| 3. Attention and engagement | Partial | Platform video metrics + own instrumentation + vendor scores | No raw OM SDK access, vendor scores not comparable, no outcome-linked public data |
| 4. Audience segmentation | Partial | Platform demographic breakdowns + brand-lift surveys + own RCTs | Thresholds, limited breakdown combinations, minors and sensitive-data law |
| 5. Rewarded-ad value exchange | Partial (first-party only) | Own SDK events + mediation ILR APIs | Need a game you control or a studio partner; no public benchmarks |
| 6. Competitive/creative intel | Partial / Paid | Ad libraries + licensed vendors | No competitor performance data; scraping risk; vendor redistribution limits |

### 1. Delivery and cost metrics

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Google Ads API | Yes, with customer OAuth | Ad/asset level; PMax only to asset group and channel, no ad group or ad ([PMax reporting](https://developers.google.com/google-ads/api/performance-max/reporting)) | API believed free [unverified]; audit effort | Low under RMF and terms | Monthly releases with fast sunsets (v20 retired 10 Jun 2026) ([SE Land](https://searchengineland.com/google-ads-api-v20-sunset-set-for-june-10-476276)) [secondary] |
| Meta Insights API | Yes | Ad level; age, gender, country, region, platform position, device, hourly, creative-asset breakdowns ([Meta breakdowns](https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights/breakdowns)) | Free | Low if per-client silos | Some breakdowns async-only or opt-in since Aug 2026; DMA replaced by Comscore Markets from 22 Jun 2026 ([Meta OCC 2026](https://developers.facebook.com/documentation/ads-commerce/marketing-api/out-of-cycle-changes/occ-2026.md)) |
| Amazon Ads API / AMC | Yes, if eligible | Campaign/ad; AMC event-level in clean room | AMC free to Sponsored Ads advertisers since Sept 2025 ([Digital Applied](https://digitalapplied.com/blog/data-clean-rooms-advertising-2026-marketer-decision-guide)) [secondary] | Medium: eligibility clause, purpose limits | Unified reporting API still beta; legacy report pages end 31 Dec 2026 ([PPC Land](https://ppc.land/amazon-ads-unified-reporting-exits-beta-and-takes-two-old-tools-with-it/)) [secondary] |
| TikTok Business API | Yes | Ad level; age/gender/country only with basic metrics; conversions not by country ([Supermetrics](https://docs.supermetrics.com/docs/good-to-know-about-tiktok-ads)) [secondary] | Free | Low | Spend latency 48 h; custom attribution windows UI-only [secondary]; official docs not reviewed |
| Yahoo! JAPAN (LY) Ads API | Yes, per-company contract | Search and Display; JPY and JST only ([LY Ads API FAQ](https://ads-developers.yahoo.co.jp/en/ads-api/faq/faq_en.html)) | Free API; contract overhead | Low | 1-5 QPS; 1M-row report cap; test accounts return no performance data |
| LINE Ads API | Yes, corporate application | Not verified | Free | Low | Japanese-only application manual ([LINE Developers](https://developers.line.biz/en/docs/line-ads-api/about/)); 2 req/s, Asia/Bangkok time zone via API ([Supermetrics](https://docs.supermetrics.com/docs/good-to-know-about-line-ads)) [secondary] |
| Kakao Moment / Naver (Korea) | Yes | Account to creative ([Kakao](https://developers.kakao.com/docs/latest/en/kakaomoment/report)) | Free | Low | 1 call per 5 s; 31-day max range; figures restate until 08:00 next day |
| Walmart Connect | Yes, via partner network | Display and Sponsored Search | Partner onboarding | Low | "Reporting Only" partner type exists ([Walmart](https://developer.walmart.com/advertising-partners/docs/partner-types-and-api-access)); other US retail networks unverified |
| Connector vendors (Fivetran, Airbyte, Supermetrics) | Yes | Same as source | Fivetran $12k/yr minimum ([Airbyte comparison](https://airbyte.com/compare/fivetran-vs-airbyte)) [vendor claim]; Airbyte Core free self-hosted | Low | You inherit their schema and coverage gaps |
| Public datasets | No for real campaigns | n/a | Free | n/a | No public cross-platform spend data exists |

### 2. Conversion, affiliate, purchases and attribution

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Platform-reported conversions | Yes | Per platform, per its own windows | Free | Low | Each platform credits itself; Meta view windows cut to 1 day ([Meta](https://developers.facebook.com/blog/post/2025/10/16/ads-insights-api-metric-availability-updates/)); off-Meta actions lose region/hourly |
| Affiliate APIs (Impact, Awin) | Yes, brand side | Impact: daily click export jobs ([Impact](https://integrations.impact.com/brand-api-reference/reference/clicks)); Awin: transaction rows ([Supermetrics Awin](https://docs.supermetrics.com/docs/awin-report-building-guide.md)) [secondary] | Free with account | Low | Publisher-side visibility is narrower |
| Rakuten Advertising | Partial | Saved-report API URLs ([Clario](https://docs.clar.io/connecting-your-data/rakuten)) [secondary] | Free with account | Low | Reportedly migrating programs to impact.com from 2026 ([AM Navigator](https://www.amnavigator.com/blog/2026/05/04/impact-rakuten-alliance-affiliate-marketing/)) [secondary, unverified]; Japan network coverage unconfirmed |
| A8.net, ValueCommerce, Moshimo | Partial | File export only | Free | Medium if scraping a logged-in dashboard | No documented public API found ([A8.net](https://www.a8.net/en/whya8/)) [unverified negative] |
| MMPs (Adjust, Singular, AppsFlyer) | Yes, customer-owned | Raw user-level exports to S3/GCS ([Adjust](https://www.help.adjust.com/en/article/raw-data-exports)) | Singular free to 15k paid conversions, AppsFlyer $0.07/conversion ([Airbridge](https://www.airbridge.io/tips/mobile-attribution-pricing-plans-contract-terms)) [vendor claim] | Medium: personal data | iOS limited to SKAN/AdAttributionKit aggregates |
| Apple SKAN 4 / AdAttributionKit | Yes, aggregate | 3 postbacks (0-2, 3-7, 8-35 days); fine value only in first postback at higher crowd-anonymity tiers ([Adjust SKAN 4](https://help.adjust.com/en/article/how-skadnetwork-4-works)) [secondary] | Free | Low | No user IDs; delays up to 144 h per postback |
| Clean rooms (ADH, AMC, AWS) | Partial, per advertiser | Event-level inside, aggregate out; ADH 50-user minimum [secondary] | AWS Clean Rooms $2 per CRPU-hour ([Digital Applied](https://digitalapplied.com/blog/data-clean-rooms-advertising-2026-marketer-decision-guide)) [secondary] | Low-medium | SQL-heavy, single-platform, needs customer-owned access |
| Open-source MMM / geo | Yes | Weekly or daily, ideally geo-level | Free; GPU recommended for Meridian | Low | Needs 2+ years of clean history; GeoX needs ≥10 geos, 50+ recommended ([TechWyse](https://www.techwyse.com/news/platform-updates/google-meridian-geox-global-launch-brand-signals-agentic-tools)) [secondary] |
| Public datasets (Criteo) | Yes, non-commercial | Click/conversion/delay logs | Free | Medium: CC BY-NC-SA 4.0 blocks commercial use ([Criteo](https://ailab.criteo.com/criteo-sponsored-search-conversion-log-dataset/)) | Anonymized features; no causal MTA ground truth |

### 3. Attention and engagement

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Platform video metrics | Yes | Meta: p25-p100, ThruPlay, avg watch time, not combinable with hourly ([Meta](https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights/breakdowns)) | Free | Low | Google Ads video field list not verified; no per-impression skip time |
| OM SDK / OMID | Only as a verification vendor | Per impression: % in view, obstruction reasons, quartiles, skip, volume ([OMID v1.5](https://iabtechlab.com/wp-content/uploads/2024/08/OMID_API_v1.5.pdf)) | Integration work | Low | Requires being embedded in the ad's verification script |
| Own instrumentation (IntersectionObserver, player events, VAST tracking) | Yes, on inventory you control | Per impression, ms-level | Low | Medium: consent and TBA notice in Japan | Not MRC-accredited; validity vs MRC not established in notes |
| Attention vendors (DV, IAS, Adelaide, Lumen) | Paid, via partner integrations | Scores per placement/impression | Not public [unverified] | Low | Scores not comparable across vendors ([PPC Land](https://ppc.land/attention-metrics/)) [secondary] |
| Webcam eye-tracking panels | Yes, small scale | Per participant | Prolific fee 42.8% on top of reward ([Usercall](https://www.usercall.co/post/prolific-pricing)) [vendor claim] | High: biometric/special-category rules | Effect sizes 20-27% smaller than lab ([Behavior Research Methods](https://link.springer.com/article/10.3758/s13428-023-02221-2)) |
| Public datasets | Partial | Teads: 3M impressions with `seconds_played`, CC0 ([Teads](https://engineering.teads.com/?p=389)) | Free | Low | Only open watch-time set found; no attention-to-outcome labels |

### 4. Audience segmentation

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Platform demographic breakdowns | Partial | Age, gender, geo, device; only specific combinations ([Meta](https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights/breakdowns.md)) | Free | Low (aggregate) | Numeric suppression thresholds unpublished; full cube cannot be rebuilt |
| Advertiser's own audience structure | Yes | Ad set / audience naming | Free | Low | Interest and psychographic data only exists as the advertiser defined it |
| Google Brand Lift | Yes, with spend | Slices need ≥250 responses ([DV360 Help](https://support.google.com/displayvideo/answer/9570506?hl=en)) | Min $5k-$15k per question over 10 days by country group | Low | Detecting a 4% lift takes 1,200-2,800 responses |
| Survey panels (Rakuten Insight, Cint, Dynata, Prolific) | Paid | Respondent level | Quote-based [unverified] | Medium | No published rate cards except Prolific [vendor claim] |
| Own RCT / holdouts | Yes, where you control delivery | User or geo | Media cost | Medium | Requires ad-server counterfactual logging for ghost ads |
| Public uplift data (Criteo Uplift v2) | Yes, non-commercial | 13.98M randomized rows ([Criteo](https://ailab.criteo.com/?p=859)) | Free | NC licence | Anonymized covariates |

### 5. Rewarded ads and value exchange

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Own game SDK events | Yes, if you control a game | Per offer, per impression | Engineering | Medium-high: minors, COPPA, APPI under-16 | Needs a game or studio partner |
| AppLovin MAX User-Level Ad Revenue | Yes, publisher key | Per impression: format, placement, IDFA/IDFV, user ID, revenue, custom data ([AppLovin](https://support.applovin.com/en/max/reporting-apis/user-level-ad-revenue-api)) | Free | Medium: device IDs | 45-day window; available 8 h after UTC day |
| LevelPlay ILR | Yes, publisher key | Hour-level timestamp with user ID, ad unit, A/B group and segment ([LevelPlay ILR](https://docs.unity.com/grow/levelplay/platform/api/impression-level-revenue-server-side)) | Free | Medium | 14-day window; revised for 2 days; creative ID blank for Google, Meta and others |
| AdMob, Liftoff, Pangle | Yes, publisher key | Aggregate; Liftoff has `incentivized` dimension with views/completes ([Liftoff](https://support.vungle.com/hc/en-us/articles/211365828)) | Free | Low | AdMob has no rewarded-specific metrics; Pangle 100k-row cap |
| Public benchmarks | Weak | US rewarded eCPM Q2 2024 iOS $24.39 / Android $30.25 ([Playio](https://blog.playio.co/mobile-game-ecpm-benchmarks-2026)) [secondary] | Free | n/a | No Japan rewarded eCPM or any opt-in benchmark found |
| Public datasets | No | n/a | n/a | n/a | None located |

### 6. Competitive and creative intelligence

| Source | Obtainable? | Granularity | Cost | Legal risk | Gaps |
|---|---|---|---|---|---|
| Meta Ad Library API | Yes, with ID verification | Creative text, dates, platforms; spend/impression ranges only for political and EU ads ([metapi.io](https://metapi.io/compare/facebook-ad-library-api)) [secondary] | Free | Low | No commercial-ad performance; Japan coverage unconfirmed |
| Google political ads BigQuery | Yes | Creative-level, impression buckets ([Google Cloud](https://cloud.google.com/blog/topics/developers-practitioners/how-get-started-political-ads-transparency-report-dataset)) | BigQuery query cost | Low | Election advertisers only; current update status unverified |
| Google Transparency Center, LinkedIn library | Browser only | Creative | Free | Medium if scraped | No API ([adlibrary.com](https://adlibrary.com/posts/eu-dsa-ad-repositories-developers)) [secondary] |
| Licensed vendors (Sensor Tower/Pathmatics etc.) | Paid | Modeled spend, creatives | $30k-$300k+/yr, median ~$74k; API often $5k-$20k extra ([Sonar](https://trysonar.app/blog/sensor-tower-pricing.md)) [vendor claim] | Low; redistribution limits likely [unverified] | Japan coverage not researched |
| Logged-off scraping of public pages | Technically yes | Whatever is public | Engineering | Medium | Contract claims remain live; hiQ paid $500k and accepted an injunction ([ZwillGen](https://www.zwillgen.com/alternative-data/hiq-v-linkedin-wrapped-up-web-scraping-lessons-learned/)) |
| Logged-in or device-farm scraping | Possible | Rich | High | High | Meta disabled NYU Ad Observer researchers' accounts in 2021 ([Rappler](https://www.rappler.com/technology/social-media/facebook-disables-new-york-university-accounts-studying-political-ads-platform)) |
| Creative datasets (Pitt Ads, MM-AU) | Yes, research | 64,832 image ads, 3,477 videos with topic/sentiment labels ([Pitt Ads](https://people.cs.pitt.edu/~kovashka/ads/)) | Free | Licence unclear | Human ratings, not behavioural outcomes |

## Data source catalogue

This catalogue lists each source with its access path and the operational limits that affect pipeline design. Items in the matrix above are not repeated in full.

### Ad platform APIs (customer-authorized)

| Platform | Access path | Lookback / retention | Rate and freshness notes |
|---|---|---|---|
| Google Ads | Developer token: Test, Explorer (2,880 ops/day, auto-approvable), Basic (15,000 ops/day, brand verification), Standard (unlimited, ~10 business-day audit) ([Google](https://developers.google.com/google-ads/api/docs/access-levels)) | No stated limit; change events 30 days [secondary] | Monthly API releases since 2026 ([SE Roundtable](https://www.seroundtable.com/google-ads-api-2026-releases-40059.html)) [secondary] |
| DV360 / CM360 | Not researched | 730 days most reports; Floodlight 60 days ([Adverity](https://docs.adverity.com/guides/configuring-data-collection/historical-data-limitations.html)) [secondary] | Access model unverified |
| Meta Marketing API | Business app, `ads_read`, Business Verification (App Review specifics unverified) | Totals 37 months; unique/hourly 13 months; frequency 6 months | Some breakdowns async-only since Aug 2026 |
| Amazon Ads / AMC | Login with Amazon OAuth; AMC instance access granted by advertiser; AMC markets include Japan ([Amazon](https://advertising.amazon.com/resources/whats-new/amc-api-available-on-amazon-ads-api)) | SP 95 days, SB/SD 60 days [secondary]; AMC 13 months per Adverity vs 25 months per Digital Applied (conflict) | Export to Google Sheets/Looker Studio restricted ([Funnel](https://help.funnel.io/en/articles/5988598-destination-limitations-for-amazon-ads-data)) [secondary] |
| TikTok | Business Center authorization | Lifetime [secondary] | 50 req/s, 4.32M/day [secondary] |
| LinkedIn | Partner program tiers [unverified] | Performance 10 years; professional demographics 2 years ([ZenABM](https://zenabm.com/blog/linkedin-ads-reporting-api.md)) [secondary] | Demographic pivots capped at 100 values per creative per day |
| Pinterest, Snap, Reddit, X, Microsoft, Apple Ads | Advertiser OAuth (gating not researched) | Pinterest hourly 8 days; Microsoft hourly 6 months; Apple Ads daily 90 days ([Adverity](https://docs.adverity.com/guides/configuring-data-collection/historical-data-limitations.html)) [secondary] | Not researched |
| Yahoo! JAPAN (LY) | Business ID + per-company contract; outsourced developers need NDA | Not stated | Access token 1 h; 1-5 QPS |
| LINE Ads | Corporate application in LINE Ads Manager | 5 years [secondary] | Refresh every 2-3 days [secondary] |
| Kakao Moment, Naver | Biz app + permission; Naver HMAC key ([Adriel](https://docs.adriel.com/data-sources/g-n/naver-search-ads/how-to-connect.md)) [secondary] | Kakao: 31-day query window | Kakao next-day restatement |
| Ocean Engine, Tencent Ads | Official SDKs exist; foreign-developer terms unverified ([pkg.go.dev](https://beta.pkg.go.dev/github.com/tencentad/marketing-api-go-sdk@v1.7.54/pkg/model/v3)) | Unknown | Practical route is MMP callbacks ([Adjust](https://help.adjust.com/en/article/chinese-domestic-partners)) |
| Shopee Ads, Lazada | Aggregator connectors exist; official ads API unconfirmed ([Supermetrics](https://docs.supermetrics.com/docs/shopee-ads.md)) | Unknown | Lazada credits sales to click date ([BigSeller](https://www.bigseller.pro/blog/articleDetails/4011/lazada-sponsored-solution-2025.htm)) [secondary] |
| Walmart Connect | Partner network; Reporting Only type | Unknown | Near-real-time delivery API exists |
| Roku | No documented self-serve API; managed-service clients only ([Improvado](https://improvado.io/blog/roku-ad-manager)) [vendor claim] | n/a | CSV export, scheduled email |

### Publisher-side and outcome sources

| Source | What you get | Access |
|---|---|---|
| AppLovin MAX (Revenue, User-Level, Cohort APIs) | Impression-level revenue; cohort engagement rate | Publisher Report Key |
| LevelPlay | ILR via API; engagement rate and completion rate in UI/export | Bearer token |
| AdMob API | Requests, impressions, earnings by ad unit and format | Publisher OAuth |
| Liftoff Publisher API 2.0 | Views, completes, revenue with `incentivized` flag; 6 months history | Bearer key |
| Pangle Reporting API v2 | Shows, clicks, eCPM, revenue by slot type | Signed requests |
| Firebase/GA4 `ad_impression` | Ad revenue events with BigQuery export ([Firebase](https://firebase.google.com/docs/analytics/measure-ad-revenue)) | Publisher's project |
| Impact, Awin, Rakuten Advertising, Shopee Affiliate API | Clicks, transactions, commissions (pending vs validated) | Brand or publisher account |
| Adjust, Singular, AppsFlyer | Raw installs, events, SKAN postbacks, ad revenue | Customer-owned exports |

### Open datasets (prototype only)

| Dataset | Size and contents | Licence | Use it for |
|---|---|---|---|
| Criteo Attribution | 16.5M impressions, ~45K conversions, 700 campaigns, has cost and click position ([Criteo](https://ailab.criteo.com/?p=649)) | CC BY-NC-SA 4.0 | Last-touch vs MTA comparisons |
| Criteo Sponsored Search Conversion Log | 90 days, conversion delay, sale amount ([Criteo](https://ailab.criteo.com/criteo-sponsored-search-conversion-log-dataset/)) | CC BY-NC-SA 4.0 | Delayed-feedback conversion models |
| Criteo Uplift v2 | 13,979,592 rows, randomized treatment ([Criteo](https://ailab.criteo.com/?p=859)) | CC BY-NC-SA 4.0 | Incrementality and CATE pipelines |
| Criteo 1TB | ~4B rows click logs ([Criteo](https://ailab.criteo.com/criteo-1tb-click-logs-dataset/)) | CC BY-NC-SA 4.0 | CTR model scale testing |
| CriteoPrivateAd | ~100M displays, 30 days, click/visit/sale delays ([arXiv](https://arxiv.org/html/2502.12103v3)) | Not stated | Privacy-era modeling |
| Open Bandit (ZOZO, Japan) | ~26M rows with logging propensities ([ZOZO](https://research.zozo.com/data.html)) | No licence stated; research use | Off-policy evaluation |
| iPinYou | 2013 China RTB with bid and paying price ([arXiv](https://arxiv.org/pdf/1407.7073)) | No licence stated | Bid landscape |
| Teads ML Dataset #1 | 3M video impressions with watch time ([Teads](https://engineering.teads.com/?p=389)) | CC0 | Skip and watch-time models |
| KuaiRand | Short-video logs with random exposure flag ([KuaiRand](https://kuairand.com/)) | CC BY-SA 4.0 | Unbiased engagement evaluation (organic, not ads) |
| Pitt Ads, MM-AU | Creative annotations ([MM-AU](https://sail.usc.edu/~mica/MM_AU/)) | Unclear | Creative tagging |
| AuctionGym, RecoGym, Robyn/Meridian demos | Simulators and synthetic data ([AuctionGym](https://github.com/amzn/auction-gym)) | Apache-2.0 / MIT | Pipeline tests with known ground truth |

Avazu, Outbrain, Taobao/Ali-CCP, Hillstrom, Lenta and X5 were not verified by the research, so check size and licence before you plan around them.

## Japan, APAC and the Americas differ on access, money and law

### Japan

Japan's 2025 ad spend was JPY 8,062.3bn, and internet ads crossed half of it for the first time at JPY 4,045.9bn (50.2%) ([Impress Web担](https://webtan.impress.co.jp/n/2026/03/06/52272)) [secondary reproduction of Dentsu]. Video passed JPY 1 trn (+21.8%) and social reached JPY 1,306.7bn. Programmatic accounts for 88.7% of internet media cost, while performance-fee advertising, which includes affiliate, is JPY 69.9bn and the only type that shrank (-3.9%) ([TravelVoice](https://www.travelvoice.jp/20260306-159373)) [secondary]. For the build, that means API connectors cover most of the money. Affiliate is about 2% of internet media cost (JPY 69.9bn of JPY 3,309.3bn), so treat it as an add-on, and video exposure analytics targets the fastest-growing segment. EC-platform ads (JPY 244.4bn) are a sizeable, little-measured category.

Access in Japan takes paperwork. Yahoo! JAPAN requires a per-company contract and returns only JPY/JST, and LINE's API application manual is in Japanese only, so plan for Japanese-language contracting even if the engineering team works in English. No documented public API turned up for A8.net (3.7M+ publisher sites, 27,000+ advertisers), ValueCommerce or Moshimo, so plan on file exports or partnership routes [unverified negative]. Local measurement incumbents differ from US ones. AD EBiS is priced on page-view caps that reviewers say jump sharply between tiers, and tracking stops when you exceed the cap ([ITreview](https://www.itreview.jp/products/ad-ebis/price)). CyberAgent sells creative prediction (極予測AI) mainly as an agency capability ([CyberAgent](https://www.cyberagent.co.jp/news/detail/id=29953)). That weakly supports the idea that a usage-priced self-serve tool would fit the market.

Two laws shape the build. The APPI amendment (Act No. 56 of 2026) was promulgated 17 July 2026. Its stronger criminal penalties apply from 17 January 2027, and the surcharge, children's and biometric provisions take effect by Cabinet Order no later than 17 July 2028 ([A&O Shearman](https://www.aoshearman.com/en/insights/ao-shearman-on-data/amendments-to-the-act-on-the-protection-of-personal-information-promulgated)). A surcharge requires five conditions together, including money received for the conduct and more than 1,000 people affected. An analytics tool that does not sell personal data is unlikely to meet them, while reselling audience-level data would. Where consent is needed for under-16s, the legal representative must in principle be involved. Whether the enacted text tightens cookie rules is unresolved in the notes: pre-passage commentary said it would ([Classmethod](https://dev.classmethod.jp/en/articles/Personal-information-protection-law-and-cookiebot/)), but the two post-enactment summaries read do not mention cookies. Separately, the Telecommunications Business Act's external-transmission rule (Art. 27-12) requires sites and apps in covered categories (online games, SNS, news, video and others) to disclose what a third-party tag or SDK sends, to whom, for what purpose, and how to opt out ([Business Lawyers](https://www.businesslawyers.jp/articles/1206)). Your customers carry the notice duty, so ship disclosure copy alongside the SDK.

Two data points help with measurement design. Dentsu Japan's eye-tracking study of 8,000+ mobile users found recall rose from 21% for views under 1 second to 41% above 10 seconds, and that voluntary viewers were 79% more likely than forced viewers to recall at over 10 seconds ([Dentsu](https://www.dentsu.com/sg/en/our-news/dentsu-japan-international-brands-launches-introducing-the-attention-economy-an-attention-research-report-based-on-eye-tracking-data-of-ad-viewing)). Japan's mobile IAP revenue was $11B in 2025 ([Game Industry Library](https://gameindustrylibrary.com/documents/japan-game-market-insights-2025)) [secondary]. No Japan rewarded-ad eCPM or opt-in benchmark exists in the notes, so any number you produce will be new. Cross-cultural research finds country of residence predicts ad avoidance independently of demographics ([Univ. of Manchester](https://research.manchester.ac.uk/en/publications/universal-differences-in-advertising-avoidance-behavior-a-cross-c/)), so do not import US skip or avoidance baselines.

### Rest of APAC

The notes cover APAC only thinly. WPP Media put the region at US$361.8B in 2025 ([Marketing-Interactive](https://www.marketing-interactive.com/global-advertising-revenue-to-grow-in-2025-apac-second-largest)) [secondary], growing 6.7% in 2026 against 8.9% globally ([Marketing Mind](https://marketingmind.in/wpp-media-forecasts-eight-point-nine-percent-growth-in-global-ad-revenue-for-two-thousand-twenty-six/)) [secondary]. There were no per-market figures. Korea is the easiest next market. Kakao Moment has a documented report API, Naver uses HMAC-signed keys, and Adverity and Adriel already offer connectors for both, so connectivity alone will not differentiate you. China is a different problem. Ocean Engine and Tencent have SDKs, but the practical route for a foreign tool is MMP callbacks (Adjust, Tenjin), and any user-level data export hits PIPL's cross-border regime: certification from 100k individuals, CAC security assessment from 1M, effective 1 January 2026 ([Arnold & Porter](https://www.arnoldporter.com/en/perspectives/advisories/2025/11/china-requirements-personal-information-protection-certification)). Southeast Asia runs on marketplaces. Shopee has an Affiliate API with conversion and validated reports ([Shopee](https://help.shopee.sg/10/article/191702-API-Access)), and Shopee Ads and Lazada are reachable only through aggregators so far. India's DPDP Rules put the main fiduciary obligations in force on 13 May 2027 and prohibit tracking, behavioural monitoring and targeted advertising directed at children ([S.S. Rana](https://ssrana.in/articles/meity-notifies-final-digital-personal-data-protection-rules-2025/)). Vietnam's PDP Law took effect 1 January 2026, requires a transfer impact dossier within 60 days of the first cross-border transfer, and caps cross-border breach penalties at 5% of revenue ([DFDL](https://www.dfdl.com/insights/legal-and-tax-updates/vietnam-personal-data-protection-2026-what-foreign-organizations-need-to-know/)). Rewarded-ad data, affiliate networks beyond Shopee, and privacy detail for Korea, Singapore, Indonesia, Thailand and Australia were all gaps.

### Americas

The US is the largest and best-documented market. Internet ad revenue was $294.6B in 2025 (+13.9%), with social at $117.7B (+32.6%), digital video $78B and commerce media $63.4B ([IAB](https://www.iab.com/news/digital-ad-revenue-climbs-to-nearly-300b-as-iab-celebrates-30-year-anniversary/)). These categories overlap, so do not add them. Canada's digital ad revenue was forecast at $21.2B for 2025 ([IAB Canada](https://iabcanada.com/?p=42387)) and Brazil reached R$42.7B, with retail media up 37% ([Propmark](https://propmark.com.br/mercado/publicidade-digital-bate-r-42-7-bilhoes-no-brasil-em-2025-e-cresce-acima-de-12-mostra-iab-brasil/)) [secondary]. Mexico and the rest of LatAm had no reliable sizing. Amazon takes about 80% of US retail media dollars ([Everything PR](https://everything-pr.com/retail-media-2026-amazon-walmart-kroger-uber-walled-gardens)) [secondary], so after Amazon, Walmart's Reporting Only partner path is the one other confirmed retail integration. CTV is mostly closed to a third party. Plan to ingest it through advertiser exports or DSP APIs the customer already holds. Nielsen's Big Data + Panel accreditation was "under evaluation" in March 2026 ([TV Tech](https://www.tvtechnology.com/insights/analysis/mrc-raises-concerns-about-nielsen-national-big-data-panel-television-service)), so do not normalize to Nielsen audiences without a caveat.

The US affiliate market has consolidated. ShareASale shut on 6 October 2025 and moved into Awin ([Make Influence](https://www.makeinfluence.com/en/academy/rakuten-advertising-and-cj-affiliate-compared-and-why-shareasale-is-now-part-of-awin)) [secondary], and Rakuten programs are reportedly moving to impact.com, which would leave impact.com, CJ, Awin and Partnerize as the main integrations. On privacy, about 20 states had comprehensive laws by end-2025, with Maryland's data-minimization rule the strictest ([JD Supra](https://www.jdsupra.com/legalnews/on-the-ninth-day-of-data-state-of-the-1774201/)). California's ADMT rules apply from 1 January 2027 ([Hunton](https://www.hunton.com/privacy-and-cybersecurity-law-blog/newly-approved-ccpa-regulations-have-staggered-deadlines-for-compliance)). The amended COPPA rule, in force since 22 April 2026, requires separate parental consent for disclosures that are not integral to the service and names targeted advertising as one of them ([Finnegan](https://www.finnegan.com/en/insights/articles/coppas-amended-rule-is-now-in-full-effect-what-operators-need-to-know.html)). That applies directly to rewarded ads in child-directed games. Brazil's ECA Digital bans profiling minors for advertising, and ANPD sanctions begin this month, November 2026, with fines up to 10% of Brazil revenue ([Mayer Brown](https://www.mayerbrown.com/en/insights/publications/2026/04/enforcement-of-brazils-eca-digital-introduces-new-obligations-for-companies)). Canada still runs on PIPEDA while Bill C-36 waits for second reading [secondary], and Mexico replaced its data law and regulator in March 2025 ([Hunton](https://www.hunton.com/privacy-and-cybersecurity-law-blog/mexico-overhauls-federal-data-protection-law)). Configure to the strictest regime rather than writing per-state logic.

## Reference architecture: per-tenant warehouse, exposure events as the core asset

The design follows from three constraints already covered: per-client separation (Meta §5.b.ii.2), short source retention, and the need to join exposure events to outcomes. The connector side is a standard ELT pipeline. The differentiating part is the first-party event pipeline.

```
 Platform APIs ─┐                          ┌─> dbt staging -> unified marts ─┐
 Affiliate APIs ├─> Connectors (Airbyte/   │                                  ├─> Stats/ML jobs ─> Semantic layer ─> API + dashboards
 Mediation ILR ─┤   custom) ─> raw         │                                  │   (MMM, uplift,     (per tenant)
 MMP exports  ──┘   snapshots (immutable,  │                                  │    watch-time,
                    per tenant, per day) ──┘                                  │    reward models)
 Web/app/game SDK ─> Collector ─> Kafka/queue ─> ClickHouse or BigQuery events ┘
 (exposure + reward events, consent-gated)
```

### Ingestion

Start with self-hosted Airbyte or custom code for the big four platforms. Airbyte Core is free to self-host, while Fivetran charges per monthly active row with a $12,000 annual minimum ([Airbyte comparison](https://airbyte.com/compare/fivetran-vs-airbyte)) [vendor claim]. Japan and Korea connectors (LY, LINE, Kakao) will probably need custom code. Every connector should follow the same contract:

1. Pull a trailing restatement window every day, not just yesterday. TikTok spend lags 48 hours [secondary], LevelPlay revises data for two days, and Kakao restates until 08:00 the next day.
2. Write each pull as an immutable, dated raw snapshot per tenant, so you keep history after the source deletes it.
3. Record the API version, attribution window and time zone of every pull. Yahoo! JAPAN returns JST only, LINE's API reportedly uses Asia/Bangkok [secondary], and Lazada credits sales to click date.
4. Track breakdowns as separate pulls with their own grain. Platforms allow only certain combinations, so a single cube cannot be reconstructed.

### First-party event schema

Use VAST/IAB names for exposure events and a Snowplow-style `percent_progress` field, with exposure events kept separate from outcome events and joined on `ad_instance_id`. This follows the vocabularies in [Snowplow](https://docs.snowplow.io/docs/events/ootb-data/media-events/), [Segment](https://www.twilio.com/docs/segment/connections/spec/video) and [VAST tracking events](https://www.github.com/dailymotion/vast-client-js/blob/master/docs/api/vast-tracker.md). The reward flow is custom because no standard covers it.

```yaml
# Envelope on every event
event_id:            uuid v7
event_type:          string            # see lists below
schema_version:      string
tenant_id:           string            # hard partition key (per-client separation)
property_id:         string            # site, app or game
session_id:          string
user_key:            string|null       # salted per tenant; null if no consent
client_ts / server_ts: timestamp(ms)
jurisdiction:        enum[JP, KR, US-CA, BR, IN, ...]
consent:             {analytics: bool, ads_measurement: bool, source: cmp|sdk|none}
age_gate:            enum[unknown, under_13, under_16, under_18, adult]   # drives suppression
ab_assignments:      map<experiment_id, arm>
sdk_version:         string

# Exposure events: impression, viewable, not_viewable, start, first_quartile,
# midpoint, third_quartile, complete, skip, click, pause, resume, mute, unmute
ad_instance_id:      string            # one rendered ad; joins exposure, reward, outcome
ad_source:           {platform, network, campaign_id, creative_id, placement_id}
format:              enum[display, video_instream, video_outstream, rewarded_video,
                          interstitial, playable, native, audio]
percent_in_view:     int 0-100         # from IntersectionObserver or OMID geometry
in_view_ms:          int               # cumulative
percent_progress:    int 0-100         # for quartile/skip events
play_ms / duration_ms / skip_eligible_at_ms: int
audible:             bool
player_state:        enum[normal, fullscreen, minimized, pip, backgrounded]

# Reward events (custom)
reward_offer_shown:
  offer_id, placement, trigger_context      # e.g. level_fail, shop, daily_bonus
  reward_type, reward_amount
  reward_value_soft_ccy / reward_value_est_jpy   # value in game economy and estimated real value
  offer_rank_in_session, cooldown_s, ad_format_promised
reward_offer_accepted:   offer_id, latency_ms             # tap on "watch ad"
reward_offer_declined:   offer_id, decline_mode[dismiss, timeout, navigated_away], latency_ms
reward_ad_linked:        offer_id, ad_instance_id          # joins to exposure events
reward_granted:          offer_id, ad_instance_id, grant_status[granted, partial, denied],
                         deny_reason[not_completed, fill_failure, verification_failed],
                         server_verified: bool
reward_consumed:         offer_id, consumed_in[level, shop, ...], ms_after_grant   # optional
```

Opt-in rate is `accepted / shown`. Completion is `complete / start` per `ad_instance_id`. "Time sacrificed" is `play_ms` per granted reward, and you can compute it per reward value and per segment. To join to mediation revenue, write `ad_instance_id` into AppLovin's per-impression custom-data field, which the User-Level Ad Revenue API returns ([AppLovin](https://support.applovin.com/en/max/reporting-apis/user-level-ad-revenue-api)). LevelPlay ILR is hourly, so match it on user ID, hour and ad unit and accept some approximation. Experiment arms go into LevelPlay's A/B testing field so revenue rows carry the arm ([LevelPlay ILR](https://docs.unity.com/grow/levelplay/platform/api/impression-level-revenue-server-side)). The collector should drop identifiers at ingest when consent is false or `age_gate` is under 16 in Japan, and treat under-13 traffic in the US the same way.

On cost, Segment prices by tracked users and RudderStack and PostHog by event ([CostBench](https://costbench.com/compare/segment-vs-rudderstack/)) [secondary]. Ad-exposure events are high volume per user, so a thin custom collector writing to a queue and then ClickHouse or BigQuery will cost less than an MTU-priced CDP.

### Storage

Ad-platform reporting data is small, so BigQuery on-demand is enough. A blog comparison put 30 TB scanned per month at about $150 on BigQuery against $400-800 for a three-node ClickHouse Cloud setup ([OneUptime](https://oneuptime.com/blog/post/2026-03-31-clickhouse-vs-bigquery-cost-performance/markdown)) [secondary; check current list prices]. Consider ClickHouse only when exposure-event volume makes per-scan pricing hurt. Use one dataset or schema per tenant for platform-sourced data so you comply with Meta's separation clause by construction. Put cross-tenant aggregates in a separate store that only receives de-identified, thresholded data, and only once you have written permission from each platform.

### Modeling

Use `dbt_ad_reporting` as a schema blueprint and remap its staging models if you are not on Fivetran. Core marts:

| Mart | Grain | Notes |
|---|---|---|
| `fct_ad_delivery_daily` | tenant × platform × date × ad × breakdown_set | Spend in source and reporting currency; source time zone kept |
| `fct_platform_conversions` | + attribution_window, action_type | Never summed across platforms without dedup flag |
| `fct_affiliate_transactions` | transaction | Status pending/confirmed/reversed; settlement lag |
| `fct_mmp_installs_events`, `fct_skan_postbacks` | event / postback | SKAN coarse vs fine values separated |
| `fct_ad_exposure` | ad_instance_id | Max in-view %, in-view ms, furthest quartile, skip time |
| `fct_reward_funnel` | offer_id | shown → accepted → started → completed → granted → consumed, plus revenue |
| `fct_experiments` | experiment × arm × unit | Assignment log for holdouts and reward tests |

### Statistics and ML

| Question | Method | Calibrate or validate with |
|---|---|---|
| Channel contribution and budget | Meridian or PyMC-Marketing (Bayesian MMM) | Geo experiments via GeoLift ([GeoLift](https://github.com/facebookincubator/GeoLift)) or Meridian GeoX |
| Incrementality | Holdouts, ghost ads where the ad server supports it, geo tests | Criteo Uplift v2 during prototyping |
| Segment response | Uplift meta-learners vs causal forest | On Criteo Uplift, an S-learner scored best on Qini (0.376) and the top 20% by predicted effect captured 77.7% of incremental conversions ([arXiv 2604.06123](https://arxiv.org/abs/2604.06123)) [preprint] |
| Conversion delay | Delayed-feedback model; test Weibull against exponential delays ([arXiv 1710.08583](https://ar5iv.labs.arxiv.org/html/1710.08583)) | Criteo conversion logs |
| Skip and watch time | Mixture model with a spike at skip eligibility plus a long tail | Most YouTube skips came at the first opportunity; only 29% of exhibitions completed ([Arantes et al.](https://www.arxiv.org/pdf/1604.07890)); Teads data |
| Attention score | Predictive model on exposure features | Small consented eye-tracking panel + brand-lift survey; report as a modeled score, consistent with the IAB/MRC guidelines that call attention probabilistic and not a currency ([IAB](https://www.iab.com/guidelines/attention-measurement)) |
| Reward value elasticity | Multi-arm randomized reward amounts; Bayesian dose-response | Expect a non-monotonic curve. Bae et al. found a U-shaped link between ad aversion and IAP ([ICIS 2024](https://aisel.aisnet.org/icis2024/user_behav/user_behav/25)), and Tencent field tests raised rewarded views 13-19% with adaptive design ([NUS](https://iora.nus.edu.sg/?p=28099)) [talk abstract only] |

Every observational output (MTA, segment CTR gaps, rewarded-engager comparisons) should carry a bias label in the UI, citing the Gordon et al. result.

### Serving

Put a semantic layer over the marts so metric definitions (opt-in, completion, attention seconds, ROAS by window) live in one place. Expose a per-tenant API and dashboards. For Google's RMF, a reporting-only tool must show required columns by default and at least the last 30 days when no custom range is set ([RMF](https://developers.google.com/google-ads/api/docs/api-policy/rmf)). Suppress small cells in segment views. Google itself requires 250 responses per Brand Lift slice and, per a secondary source, 50 users per ADH aggregate, which gives you a reasonable floor to copy.

## Roadmap: Phase 0 plus four phases over about 18 months

Durations and team sizes are [estimate]. The only external timing data in the notes is Dreamdata, whose three founders took about 12 months to reach their first 10 paying customers on a BigQuery-based stack ([Dreamdata](https://dreamdata.io/blog/dreamdata-story)).

| Phase | Window | Scope | Exit milestones |
|---|---|---|---|
| 0. Groundwork | Weeks 0-6 | Legal review (platform terms, APPI, TBA, COPPA); apply for Google Explorer token, Meta business app, Amazon eligibility check; pick warehouse | Written legal memo on cross-client benchmarks and Amazon eligibility; developer accounts created |
| 1. Prototype on open data | Months 1-3 | Pipelines and models on Criteo (attribution, conversion log, uplift), Teads watch-time, Open Bandit, MMM on Robyn/Meridian demo or simulated data, AuctionGym for bidding | Delayed-feedback model beats naive CVR on held-out Criteo data; uplift pipeline reproduces published Qini within tolerance; MMM recovers known parameters on simulated data; watch-time mixture fits Teads. All internal-only because of NC licences |
| 2. First-party instrumentation | Months 3-8 | Web SDK (IntersectionObserver, Page Visibility, HTML5/VAST player events), Unity/mobile reward SDK, collector, consent and TBA disclosure kit; ingest AppLovin/LevelPlay ILR for a test game or partner studio | Events flowing for one owned property and one game; opt-in, completion and grant rates computed daily; first randomized reward-size test with ≥3 arms reaches planned sample; ILR join rate measured |
| 3. Customer-authorized connectors | Months 6-12 | Google Ads (Basic then Standard), Meta, Amazon (if eligible), TikTok, LY, LINE; per-tenant storage; dbt marts; daily restatement windows; 3-5 design partners, ideally Japan-based | Standard access audit passed; ≥30 days of uninterrupted snapshots per partner; spend reconciles to each platform console within ~1-2%; one API version migration done without downtime |
| 4. Advanced modeling | Months 12-18+ | MMM with geo calibration (GeoLift/GeoX), holdout tooling, uplift segments, attention model calibrated on a small eye-tracking panel, competitive module on Ad Library + licensed vendor if budget allows; Korea connectors | First MMM calibrated against a live geo test for a design partner; attention model validated against brand-lift outcomes; paid pilot |

Run Phases 2 and 3 in parallel once Phase 1 has proven the warehouse and modeling path. If you have to cut, defer the competitive module and the APAC connectors. Without first-party instrumentation you have built another connector hub, and Adverity, Supermetrics and Funnel already sell that.

## Risks and open questions

### Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| API churn | Google releases monthly; Meta removed attribution windows and gated breakdowns within 2026 | Version-pinned connectors, contract tests against sandbox accounts, a budgeted maintenance rotation |
| Terms forbid pooled data | Meta separation and no-sale clauses; Amazon purpose limits; Google silent | Per-tenant silos by design; benchmarks only with written approval |
| Amazon eligibility exclusion | Companies running significant ecommerce, DSPs or ad networks are excluded | Confirm before building; otherwise ingest Amazon via customer-uploaded exports |
| Observational bias sold as truth | Errors of ~3x are common (Gordon et al.) | Experiments in the product; bias labels on observational outputs |
| Privacy regimes moving | APPI Cabinet Order by July 2028; India May 2027; Brazil sanctions Nov 2026; California ADMT Jan 2027 | Aggregate-first design, consent and age flags in the envelope, strictest-regime defaults |
| Minors in games | COPPA separate consent for targeted ads; APPI under-16; Brazil and India bans on profiling children | Only contextual mode for child-directed or unknown-age traffic; no persistent IDs leave the device |
| Biometric data from eye-tracking | EDPB says explicit consent will "in most cases" be needed for biometric recognition ([Hunton](https://www.hunton.com/privacy-and-cybersecurity-law-blog/edpb-adopts-guidelines-on-data-processing-through-video-devices)); APPI adds "specified biometric" rules | Keep gaze data in a consented research panel, store derived aggregates only, run a DPIA |
| NC dataset licences | All verified Criteo sets are CC BY-NC-SA 4.0 | Use them for internal benchmarking only; ship no models trained on them |
| Weak public benchmarks | Rewarded and attention benchmarks are mostly vendor-funded; Kantar found no correlation between channel attention and brand contribution across 873 campaigns ([PPC Land](https://ppc.land/attention-metrics/)) [secondary] | Present vendor numbers as context only; validate attention against your own outcomes |
| Japan contracting friction | Per-company contracts, Japanese-only docs, NDA for outsourced developers | Budget legal and translation time; apply early |
| Crowded connector market | Adverity, Adriel, Supermetrics already cover Korea and SEA | Compete on exposure data and experiments, not connector count |

### Open questions

1. Does the enacted APPI amendment tighten cookie and "personal related information" rules, and when does the Cabinet Order land? Check the Act text and PPC guidance.
2. Will Google, Meta and Amazon approve de-identified cross-client benchmarks or model training on client data? No source answered this for any of the three.
3. Who builds this? An in-house build at a company that runs a marketplace or ad network faces the Amazon exclusion and may get internal panel or ad data. An independent build faces the opposite trade-offs, and a team member's employer IP terms come into play.
4. Can you get a game for reward experiments, either your own or a partner studio's, and on what data-sharing terms? The notes found no partnership precedents.
5. Do LINE Ads and Yahoo! JAPAN expose video quartiles and demographic breakdowns? Not verified.
6. Do A8.net, ValueCommerce or Moshimo offer partner APIs under NDA?
7. Does the Meta Ad Library API return Japanese commercial ads at all? The notes describe it as political plus EU only.
8. What do Japanese panels (Rakuten Insight, Macromill, Intage) charge for an attention-calibration study with webcam eye-tracking, and has webcam gaze been validated on Japanese participants?
9. Have any attention vendors been accredited under the final November 2025 IAB/MRC guidelines?
10. What are the official TikTok, Meta App Review and LinkedIn partner access requirements? The notes rely on third-party connector documentation.

## What we need to get started

| Category | Item | Lead time / cost |
|---|---|---|
| Accounts and API access | Google Ads manager account + developer token (Explorer now; Basic needs brand verification; Standard audit ~10 business days) | Weeks; free [unverified] |
| | Meta Business-type app with `ads_read`, Business Verification, App Review | Weeks [unverified]; free |
| | Amazon Ads API application after an eligibility check; AMC access through a design partner | Unknown; free |
| | TikTok for Business developer app | Not researched |
| | LY Ads API Business ID and contract; LINE Ads API application in LINE Ads Manager | Weeks; Japanese-language paperwork |
| | AppLovin MAX and LevelPlay publisher accounts on a test game; Firebase project | Days; free |
| | Optional: Walmart Connect partner network, Kakao Biz app | Later phase |
| Datasets | Criteo attribution, conversion log, uplift v2 (internal only), Teads ML Dataset #1 (CC0), Open Bandit, KuaiRand, Robyn/Meridian demo data, AuctionGym | Free; confirm download links still work |
| Legal checks | Platform terms memo (Meta §3, §5; Amazon §1, §2(o), §5; Google RMF and terms); APPI 2026 and TBA Art. 27-12 disclosure kit; COPPA and APPI under-16 handling for games; CC BY-NC-SA usage policy; GDPR/APPI biometric review before any eye-tracking; scraping policy (logged-off public pages only, or none) | 4-6 weeks of counsel time [estimate] |
| Team [estimate] | 2 backend/data engineers (connectors, collector, warehouse); 1 statistician or data scientist (MMM, experiments, uplift); 1 mobile/game engineer from Phase 2 (half-time); part-time privacy counsel and a bilingual product owner for Japan contracts | Phases 1-3 |
| Infrastructure | BigQuery (or ClickHouse later), Airbyte self-hosted, dbt Core, orchestrator, one T4-class GPU for Meridian (recommended by the [Meridian README](https://github.com/google/meridian)) | Low hundreds of USD/month at prototype scale [estimate] |
| Year-one budget ballparks [estimate] | Infrastructure $5k-$20k; Fivetran instead of Airbyte adds ≥$12k; Brand Lift validation ≥$5k per question in tier-A countries; eye-tracking panel pilot $5k-$15k (Prolific fee 42.8% on rewards); licensed ad-intel $30k-$70k for a small team if you buy it (defer); counsel $20k-$50k | $35k-$90k without ad-intel, $65k-$160k with it, excluding salaries |

## Conclusion

Platform access rules shape this product more than any engineering choice. Ad platforms hand any authorized tool the same delivery numbers, so a dashboard that merges Google, Meta, Amazon and LINE spend has no moat, and its maintenance cost grows with every monthly API release. No platform reports, per impression, how long an ad stayed in view, when a viewer skipped, or whether a player accepted 30 seconds of video for 50 gems and then spent them. You can only get that by instrumenting it yourself. Owning the instrumentation also lets you run experiments, which the Facebook RCT comparisons showed observational attribution cannot match.

Treat Japan as the first market. The money is behind APIs, the local measurement tools are priced for page views rather than built for exposure data, the rewarded-ad and attention benchmarks for Japan do not exist yet, and the APPI timeline gives you until mid-2028 to build consent and age handling properly. The first concrete step is the legal memo on cross-client data use and Amazon eligibility, because its answer decides whether this becomes a per-tenant SaaS product, an internal tool, or something that cannot use Amazon at all.
