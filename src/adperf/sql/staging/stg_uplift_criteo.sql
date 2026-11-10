-- requires: raw.criteo_uplift
-- Criteo Uplift v2.1: randomised incrementality tests, 85% treated. `exposure` is whether a
-- treated user actually saw an ad; it is post-treatment, so it is kept out of the features.
CREATE OR REPLACE VIEW staging.stg_uplift_criteo AS
SELECT
    'criteo' AS dataset,
    CAST(rowid AS VARCHAR) AS unit_id,
    CASE WHEN CAST(treatment AS INTEGER) = 1 THEN 'treatment' ELSE 'control' END AS treatment_arm,
    CAST(treatment AS INTEGER) AS treatment,
    CAST(visit AS DOUBLE) AS visit,
    CAST(conversion AS DOUBLE) AS conversion,
    CAST(f0 AS DOUBLE) AS f0, CAST(f1 AS DOUBLE) AS f1, CAST(f2 AS DOUBLE) AS f2,
    CAST(f3 AS DOUBLE) AS f3, CAST(f4 AS DOUBLE) AS f4, CAST(f5 AS DOUBLE) AS f5,
    CAST(f6 AS DOUBLE) AS f6, CAST(f7 AS DOUBLE) AS f7, CAST(f8 AS DOUBLE) AS f8,
    CAST(f9 AS DOUBLE) AS f9, CAST(f10 AS DOUBLE) AS f10, CAST(f11 AS DOUBLE) AS f11
FROM raw.criteo_uplift;

CREATE OR REPLACE VIEW staging.stg_uplift_outcomes_criteo AS
SELECT dataset, unit_id, treatment_arm, treatment, 'visit' AS outcome_name, visit AS outcome
FROM staging.stg_uplift_criteo
UNION ALL
SELECT dataset, unit_id, treatment_arm, treatment, 'conversion', conversion
FROM staging.stg_uplift_criteo;
