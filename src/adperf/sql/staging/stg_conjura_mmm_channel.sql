-- requires: raw.conjura_mmm
-- One row per Conjura MMM series, day and paid channel that has a value that day.
-- A channel the series did not use is NULL in the file and has no row here; a zero stays 0.
-- Each value is cast first: a column that is empty throughout a file reads as text.
-- Spend is in the series' currency_code. No purchases here: the file has none per channel.
CREATE OR REPLACE VIEW staging.stg_conjura_mmm_channel AS
WITH long AS (
    UNPIVOT (
        SELECT
            mmm_timeseries_id, territory_name, date_day, currency_code,
            {'spend': google_paid_search_spend::DOUBLE, 'clicks': google_paid_search_clicks::DOUBLE,
             'impressions': google_paid_search_impressions::DOUBLE} AS google_paid_search,
            {'spend': google_shopping_spend::DOUBLE, 'clicks': google_shopping_clicks::DOUBLE,
             'impressions': google_shopping_impressions::DOUBLE} AS google_shopping,
            {'spend': google_pmax_spend::DOUBLE, 'clicks': google_pmax_clicks::DOUBLE,
             'impressions': google_pmax_impressions::DOUBLE} AS google_pmax,
            {'spend': google_display_spend::DOUBLE, 'clicks': google_display_clicks::DOUBLE,
             'impressions': google_display_impressions::DOUBLE} AS google_display,
            {'spend': google_video_spend::DOUBLE, 'clicks': google_video_clicks::DOUBLE,
             'impressions': google_video_impressions::DOUBLE} AS google_video,
            {'spend': meta_facebook_spend::DOUBLE, 'clicks': meta_facebook_clicks::DOUBLE,
             'impressions': meta_facebook_impressions::DOUBLE} AS meta_facebook,
            {'spend': meta_instagram_spend::DOUBLE, 'clicks': meta_instagram_clicks::DOUBLE,
             'impressions': meta_instagram_impressions::DOUBLE} AS meta_instagram,
            {'spend': meta_other_spend::DOUBLE, 'clicks': meta_other_clicks::DOUBLE,
             'impressions': meta_other_impressions::DOUBLE} AS meta_other,
            {'spend': tiktok_spend::DOUBLE, 'clicks': tiktok_clicks::DOUBLE,
             'impressions': tiktok_impressions::DOUBLE} AS tiktok
        FROM raw.conjura_mmm
    )
    ON google_paid_search, google_shopping, google_pmax, google_display, google_video,
       meta_facebook, meta_instagram, meta_other, tiktok
    INTO NAME channel VALUE m
)
SELECT
    mmm_timeseries_id AS series_id,
    territory_name AS territory,
    CAST(date_day AS DATE) AS date,
    currency_code AS currency,
    channel,
    m.spend AS spend,
    m.clicks AS clicks,
    m.impressions AS impressions
FROM long
WHERE m.spend IS NOT NULL OR m.clicks IS NOT NULL OR m.impressions IS NOT NULL;
