-- requires: raw.ga360_sessions
CREATE OR REPLACE VIEW staging.stg_ga360_sessions AS
SELECT
    strptime(day, '%Y%m%d')::DATE AS session_date,
    to_timestamp(visit_start_time) AS session_start,
    full_visitor_id,
    full_visitor_id || '-' || CAST(visit_id AS VARCHAR) AS session_key,
    visit_number,
    channel_grouping,
    traffic_source,
    traffic_medium,
    traffic_campaign,
    device_category,
    coalesce(visits, 0) AS visits,
    coalesce(transactions, 0) AS transactions,
    coalesce(transaction_revenue, 0) / 1e6 AS revenue_usd
FROM raw.ga360_sessions;
