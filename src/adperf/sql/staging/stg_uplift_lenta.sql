-- requires: raw.uplift_lenta
-- Lenta SMS campaign: group is 'test' or 'control'; response_att is the target.
CREATE OR REPLACE VIEW staging.stg_uplift_lenta AS
SELECT
    'lenta' AS dataset,
    CAST(row_id AS VARCHAR) AS unit_id,
    "group" AS treatment_arm,
    CAST("group" = 'test' AS INTEGER) AS treatment,
    CAST(response_att AS DOUBLE) AS response_att,
    * EXCLUDE (row_id, "group", response_att, _source_file, _loaded_at)
FROM raw.uplift_lenta;

CREATE OR REPLACE VIEW staging.stg_uplift_outcomes_lenta AS
SELECT dataset, unit_id, treatment_arm, treatment,
       'response_att' AS outcome_name, response_att AS outcome
FROM staging.stg_uplift_lenta;
