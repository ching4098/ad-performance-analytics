-- requires: raw.kuairec
-- Watch events from the big and small KuaiRec matrices. watch_ratio = play_duration /
-- video_duration and can exceed 1 when a video is replayed.
CREATE OR REPLACE VIEW staging.stg_kuairec_watch AS
SELECT
    CAST(user_id AS BIGINT) AS user_id,
    CAST(video_id AS BIGINT) AS video_id,
    CAST(play_duration AS DOUBLE) AS play_duration_ms,
    CAST(video_duration AS DOUBLE) AS video_duration_ms,
    CAST(watch_ratio AS DOUBLE) AS watch_ratio,
    _part AS matrix
FROM raw.kuairec
WHERE watch_ratio IS NOT NULL;
