-- requires: raw.lambda_memorability
CREATE OR REPLACE VIEW staging.stg_lambda_memorability AS
SELECT
    CAST(video_id AS BIGINT) AS video_id,
    CAST(youtube_id AS VARCHAR) AS youtube_id,
    CAST(recall_score AS DOUBLE) AS recall_score,
    CAST(ad_details."Title" AS VARCHAR) AS title,
    CAST(ad_details."Brand" AS VARCHAR) AS brand,
    CAST(ad_details."Duration" AS VARCHAR) AS duration_text,
    TRY_CAST(regexp_extract(ad_details."Duration", '^(\d+) second$', 1) AS INTEGER) AS duration_s,
    CAST(NULLIF(ad_details."Orientation", '') AS VARCHAR) AS orientation,
    CAST(NULLIF(ad_details."Pace", '') AS VARCHAR) AS pace,
    CAST(NULLIF(ad_details."Audio", '') AS VARCHAR) AS audio_text,
    CAST(len(ad_details."Scenes") AS INTEGER) AS scene_count,
    list_transform(
        ad_details."Scenes",
        lambda s: struct_pack(
            scene_number := TRY_CAST(s."Number" AS INTEGER),
            description := CAST(NULLIF(s."Description", '') AS VARCHAR),
            colors := CAST(NULLIF(s."Colors", '') AS VARCHAR),
            emotions := CAST(NULLIF(s."Emotions", '') AS VARCHAR),
            photography_style := CAST(NULLIF(s."Photography Style", '') AS VARCHAR),
            tags := CAST(NULLIF(s."Tags", '') AS VARCHAR),
            text_shown := CAST(NULLIF(s."Text Shown", '') AS VARCHAR),
            tone := CAST(NULLIF(s."Tone", '') AS VARCHAR),
            visual_complexity := CAST(NULLIF(s."Visual Complexity", '') AS VARCHAR)
        )
    ) AS scenes,
    NULLIF(regexp_extract(_source_file, '-(train|test)-', 1), '') AS split,
    _source_file
FROM raw.lambda_memorability;
