-- requires: raw.uplift_x5_train, raw.uplift_x5_clients
-- X5 RetailHero: train rows joined to client attributes.
CREATE OR REPLACE VIEW staging.stg_uplift_x5 AS
SELECT
    'x5' AS dataset,
    CAST(t.client_id AS VARCHAR) AS unit_id,
    CASE WHEN t.treatment_flg = 1 THEN 'treatment' ELSE 'control' END AS treatment_arm,
    CAST(t.treatment_flg AS INTEGER) AS treatment,
    CAST(t.target AS DOUBLE) AS target,
    c.first_issue_date, c.first_redeem_date, c.age, c.gender
FROM raw.uplift_x5_train AS t
LEFT JOIN raw.uplift_x5_clients AS c USING (client_id);

CREATE OR REPLACE VIEW staging.stg_uplift_outcomes_x5 AS
SELECT dataset, unit_id, treatment_arm, treatment, 'target' AS outcome_name, target AS outcome
FROM staging.stg_uplift_x5;
