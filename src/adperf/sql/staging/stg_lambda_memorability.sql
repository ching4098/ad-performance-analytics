-- requires: raw.lambda_memorability
CREATE OR REPLACE VIEW staging.stg_lambda_memorability AS
SELECT * EXCLUDE (_loaded_at) FROM raw.lambda_memorability;
