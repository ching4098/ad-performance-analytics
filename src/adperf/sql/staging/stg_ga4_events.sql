-- requires: raw.ga4_events
CREATE OR REPLACE VIEW staging.stg_ga4_events AS
SELECT
    CAST(event_date AS DATE) AS event_date,
    CAST(event_ts AS TIMESTAMP) AS event_ts,
    event_name,
    user_pseudo_id,
    user_pseudo_id || '-' || CAST(ga_session_id AS VARCHAR) AS session_key,
    page_location,
    device_category,
    geo_country,
    traffic_source,
    traffic_medium,
    traffic_campaign,
    transaction_id,
    CAST(purchase_revenue_usd AS DOUBLE) AS purchase_revenue_usd,
    event_params_json,
    items_json
FROM raw.ga4_events;
