-- requires: raw.criteo_attribution
-- One row per impression. timestamp and conversion_timestamp are seconds from the
-- start of the 30-day window; conversion_timestamp is -1 when there was no conversion.
CREATE OR REPLACE VIEW staging.stg_criteo_attribution AS
SELECT
    CAST("timestamp" AS BIGINT) AS ts_offset_s,
    CAST(uid AS VARCHAR) AS user_id,
    CAST(campaign AS VARCHAR) AS campaign_id,
    CAST(click AS INTEGER) AS click,
    CAST(conversion AS INTEGER) AS conversion,
    NULLIF(CAST(conversion_timestamp AS BIGINT), -1) AS conversion_ts_offset_s,
    CAST(conversion_id AS VARCHAR) AS conversion_id,
    CAST(attribution AS INTEGER) AS attributed,
    CAST(click_pos AS INTEGER) AS click_pos,
    CAST(click_nb AS INTEGER) AS click_nb,
    CAST(cost AS DOUBLE) AS cost,
    CAST(cpo AS DOUBLE) AS cpo,
    CAST(time_since_last_click AS BIGINT) AS time_since_last_click_s,
    cat1, cat2, cat3, cat4, cat5, cat6, cat7, cat8, cat9
FROM raw.criteo_attribution;
