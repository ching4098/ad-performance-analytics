-- requires: raw.teads_watchtime
-- One row per Teads outstream video-ad auction won. seconds_played is the label.
-- user_avg_seconds_played is the viewer's past average, NULL for a first view.
CREATE OR REPLACE VIEW staging.stg_teads_watchtime AS
SELECT
    auction_id,
    to_timestamp(CAST("timestamp" AS BIGINT)) AS shown_at,
    CAST(creative_duration AS INTEGER) AS creative_duration_s,
    CAST(seconds_played AS INTEGER) AS seconds_played,
    CAST(seconds_played AS DOUBLE) / NULLIF(CAST(creative_duration AS DOUBLE), 0) AS watch_ratio,
    CAST(creative_id AS BIGINT) AS creative_id,
    CAST(campaign_id AS BIGINT) AS campaign_id,
    CAST(CAST(advertiser_id AS BIGINT) AS BIGINT) AS advertiser_id,
    CAST(placement_id AS BIGINT) AS placement_id,
    placement_language,
    CAST(website_id AS BIGINT) AS website_id,
    referer_deep_three,
    ua_country,
    ua_os,
    ua_browser,
    ua_device,
    CAST(user_average_seconds_played AS DOUBLE) AS user_avg_seconds_played
FROM raw.teads_watchtime;
