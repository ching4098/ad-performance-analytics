-- requires: raw.uplift_megafon
-- MegaFon competition data: treatment_group is 'treatment' or 'control'.
CREATE OR REPLACE VIEW staging.stg_uplift_megafon AS
SELECT
    'megafon' AS dataset,
    CAST(row_id AS VARCHAR) AS unit_id,
    treatment_group AS treatment_arm,
    CAST(treatment_group = 'treatment' AS INTEGER) AS treatment,
    CAST(conversion AS DOUBLE) AS conversion,
    * EXCLUDE (row_id, treatment_group, conversion, _source_file, _loaded_at)
FROM raw.uplift_megafon;

CREATE OR REPLACE VIEW staging.stg_uplift_outcomes_megafon AS
SELECT dataset, unit_id, treatment_arm, treatment,
       'conversion' AS outcome_name, conversion AS outcome
FROM staging.stg_uplift_megafon;
