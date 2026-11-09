-- requires: raw.uplift_hillstrom
-- Hillstrom e-mail test: two treatment arms (Mens/Womens E-Mail) against "No E-Mail".
CREATE OR REPLACE VIEW staging.stg_uplift_hillstrom AS
SELECT
    'hillstrom' AS dataset,
    CAST(row_id AS VARCHAR) AS unit_id,
    segment AS treatment_arm,
    CAST(segment <> 'No E-Mail' AS INTEGER) AS treatment,
    CAST(visit AS DOUBLE) AS visit,
    CAST(conversion AS DOUBLE) AS conversion,
    CAST(spend AS DOUBLE) AS spend,
    * EXCLUDE (row_id, segment, visit, conversion, spend, _source_file, _loaded_at)
FROM raw.uplift_hillstrom;

CREATE OR REPLACE VIEW staging.stg_uplift_outcomes_hillstrom AS
UNPIVOT (
    SELECT dataset, unit_id, treatment_arm, treatment, visit, conversion, spend
    FROM staging.stg_uplift_hillstrom
) ON visit, conversion, spend INTO NAME outcome_name VALUE outcome;
