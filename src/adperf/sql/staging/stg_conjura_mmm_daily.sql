-- requires: raw.conjura_mmm
-- One row per Conjura MMM series (a brand in one territory, or "All Territories") and day.
-- Purchases are per brand and territory, never per channel. Money is in currency_code.
-- "All Territories" rolls up the brand's country series, so never sum across territories.
-- net_value is merchandise value after discount (original price minus gross discount):
-- before shipping, tax and returns, which the dataset does not carry.
CREATE OR REPLACE VIEW staging.stg_conjura_mmm_daily AS
SELECT
    mmm_timeseries_id AS series_id,
    organisation_id AS brand_id,
    organisation_vertical AS vertical,
    organisation_subvertical AS subvertical,
    organisation_marketing_sources AS marketing_sources,
    organisation_primary_territory_name AS primary_territory,
    territory_name AS territory,
    CAST(date_day AS DATE) AS date,
    currency_code AS currency,
    CAST(first_purchases AS DOUBLE) AS first_purchases,
    CAST(all_purchases AS DOUBLE) AS all_purchases,
    CAST(all_purchases_units AS DOUBLE) AS all_purchases_units,
    CAST(all_purchases_original_price AS DOUBLE) AS all_purchases_original_price,
    CAST(all_purchases_gross_discount AS DOUBLE) AS all_purchases_gross_discount,
    CAST(all_purchases_original_price AS DOUBLE)
        - coalesce(CAST(all_purchases_gross_discount AS DOUBLE), 0) AS net_value,
    CAST(direct_clicks AS DOUBLE) AS direct_clicks,
    CAST(branded_search_clicks AS DOUBLE) AS branded_search_clicks,
    CAST(organic_search_clicks AS DOUBLE) AS organic_search_clicks,
    CAST(email_clicks AS DOUBLE) AS email_clicks,
    CAST(referral_clicks AS DOUBLE) AS referral_clicks,
    CAST(all_other_clicks AS DOUBLE) AS all_other_clicks
FROM raw.conjura_mmm;
