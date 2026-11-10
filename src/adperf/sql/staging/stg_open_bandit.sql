-- requires: raw.open_bandit, raw.open_bandit_items
-- ZOZOTOWN recommendation slots. _part is '<policy>_<campaign>', e.g. 'random_women'.
-- position: 1 left, 2 centre, 3 right.
CREATE OR REPLACE VIEW staging.stg_open_bandit AS
SELECT
    split_part(b._part, '_', 1) AS policy,
    split_part(b._part, '_', 2) AS campaign,
    CAST(b."timestamp" AS TIMESTAMPTZ) AS shown_at,
    CAST(b.item_id AS INTEGER) AS item_id,
    CAST(b.position AS INTEGER) AS position,
    CAST(b.click AS INTEGER) AS click,
    CAST(b.propensity_score AS DOUBLE) AS propensity,
    b.user_feature_0, b.user_feature_1, b.user_feature_2, b.user_feature_3,
    CAST(i.item_feature_0 AS DOUBLE) AS item_feature_0,
    i.item_feature_1, i.item_feature_2, i.item_feature_3
FROM raw.open_bandit b
LEFT JOIN raw.open_bandit_items i
    ON i._part = b._part AND CAST(i.item_id AS INTEGER) = CAST(b.item_id AS INTEGER);
