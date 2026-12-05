-- requires: raw.upworthy_packages
CREATE OR REPLACE VIEW staging.stg_upworthy_packages AS
WITH typed AS (
    SELECT
        _part AS dataset,
        CAST(package_index AS BIGINT) AS package_index,
        package_id,
        clickability_test_id AS test_id,
        CAST(created_at AS TIMESTAMP) AS created_at,
        CAST(updated_at AS TIMESTAMP) AS updated_at,
        headline,
        eyecatcher_id AS image_id,
        excerpt,
        lede,
        slug,
        share_text,
        square,
        CAST(impressions AS BIGINT) AS impressions,
        CAST(clicks AS BIGINT) AS clicks,
        CAST(significance AS DOUBLE) AS significance,
        CAST(first_place AS BOOLEAN) AS first_place,
        CAST(winner AS BOOLEAN) AS winner,
        CAST(test_week AS INTEGER) AS test_week,
        _source_file
    FROM raw.upworthy_packages
)
SELECT
    *,
    CAST(clicks AS DOUBLE) / nullif(impressions, 0) AS ctr,
    min(created_at) OVER (PARTITION BY dataset, test_id) AS test_started_at,
    CAST(min(created_at) OVER (PARTITION BY dataset, test_id) AS DATE)
        BETWEEN DATE '2013-06-25' AND DATE '2014-01-10' AS randomization_risk
FROM typed;
