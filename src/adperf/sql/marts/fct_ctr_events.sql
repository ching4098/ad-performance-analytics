-- requires_any: staging.stg_ctr_avazu_x1, staging.stg_ctr_taobaoad_x1
-- A view, not a table: Avazu_x1 alone is ~40M rows and the staging views are cheap scans.
CREATE OR REPLACE VIEW marts.fct_ctr_events AS
{{ union_all }};
