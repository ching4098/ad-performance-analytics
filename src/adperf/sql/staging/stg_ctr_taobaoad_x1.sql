-- requires: raw.reczoo_taobaoad_x1
CREATE OR REPLACE VIEW staging.stg_ctr_taobaoad_x1 AS
SELECT
    'taobaoad_x1' AS dataset,
    _part AS split,
    CAST(COLUMNS(lambda c: c IN ('label', 'click', 'clk')) AS INTEGER) AS label,
    CAST(
        struct_pack(*COLUMNS(lambda c: c NOT IN ('label', 'click', 'clk') AND NOT starts_with(c, '_')))
        AS MAP(VARCHAR, VARCHAR)
    ) AS features,
    _source_file
FROM raw.reczoo_taobaoad_x1;
