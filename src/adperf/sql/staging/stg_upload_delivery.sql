-- requires: raw.upload_delivery
-- Typed delivery rows from uploaded exports, total cut only: rows broken down by a
-- segment are other cuts of the same delivery and must not be summed into the totals.
-- When two uploads cover the same date/platform/account/campaign/ad, the most recent wins.
CREATE OR REPLACE VIEW staging.stg_upload_delivery AS
SELECT
    CAST(date AS DATE) AS date,
    platform,
    account_id,
    campaign_id,
    campaign_name,
    ad_id,
    ad_name,
    currency,
    CAST(impressions AS DOUBLE) AS impressions,
    CAST(clicks AS DOUBLE) AS clicks,
    CAST(spend AS DOUBLE) AS spend,
    CAST(conversions AS DOUBLE) AS conversions,
    CAST(conversion_value AS DOUBLE) AS conversion_value,
    CAST(video_views AS DOUBLE) AS video_views,
    CAST(video_p25 AS DOUBLE) AS video_p25,
    CAST(video_p50 AS DOUBLE) AS video_p50,
    CAST(video_p75 AS DOUBLE) AS video_p75,
    CAST(video_p100 AS DOUBLE) AS video_p100,
    _source_file,
    _loaded_at
FROM raw.upload_delivery
WHERE coalesce(breakdown, '') = ''
QUALIFY _loaded_at = max(_loaded_at) OVER (
    PARTITION BY date, platform, account_id, campaign_id, campaign_name, ad_id, ad_name
);
