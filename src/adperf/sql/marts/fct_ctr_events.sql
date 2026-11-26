-- requires_any: staging.stg_ctr_avazu_x1, staging.stg_ctr_taobaoad_x1
CREATE OR REPLACE VIEW marts.fct_ctr_events AS
{{ union_all }};
