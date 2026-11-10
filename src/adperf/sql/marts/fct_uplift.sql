-- requires_any: staging.stg_uplift_outcomes_hillstrom, staging.stg_uplift_outcomes_lenta, staging.stg_uplift_outcomes_megafon, staging.stg_uplift_outcomes_criteo, staging.stg_uplift_outcomes_x5
-- Long format: one row per unit and outcome. treatment is 1 for any treated arm.
CREATE OR REPLACE TABLE marts.fct_uplift AS
{{ union_all }};
