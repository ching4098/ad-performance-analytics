-- requires: raw.lambda_memorability
-- Passthrough until the column layout is confirmed against the real dump.
CREATE OR REPLACE VIEW staging.stg_lambda_memorability AS
SELECT * EXCLUDE (_loaded_at) FROM raw.lambda_memorability;
