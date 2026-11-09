-- requires: staging.stg_upload_delivery
-- Daily delivery per ad across uploaded platforms, with ratio metrics computed from sums.
CREATE OR REPLACE TABLE marts.fct_ad_delivery_daily AS
WITH totals AS (
    SELECT
        date, platform, account_id, campaign_id, campaign_name, ad_id, ad_name, currency,
        sum(impressions) AS impressions,
        sum(clicks) AS clicks,
        sum(spend) AS spend,
        sum(conversions) AS conversions,
        sum(conversion_value) AS conversion_value,
        sum(video_views) AS video_views,
        sum(video_p25) AS video_p25,
        sum(video_p50) AS video_p50,
        sum(video_p75) AS video_p75,
        sum(video_p100) AS video_p100
    FROM staging.stg_upload_delivery
    GROUP BY ALL
)
SELECT
    *,
    clicks / NULLIF(impressions, 0) AS ctr,
    spend / NULLIF(clicks, 0) AS cpc,
    1000 * spend / NULLIF(impressions, 0) AS cpm,
    conversions / NULLIF(clicks, 0) AS cvr,
    spend / NULLIF(conversions, 0) AS cpa,
    conversion_value / NULLIF(spend, 0) AS roas,
    video_p100 / NULLIF(video_views, 0) AS video_completion_rate
FROM totals
ORDER BY date, platform, campaign_name, ad_name;
