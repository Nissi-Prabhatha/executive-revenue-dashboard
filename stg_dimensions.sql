-- =============================================================
-- staging/stg_artists.sql
-- Clean artist + track dimension tables
-- =============================================================

CREATE OR REPLACE TABLE STAGING.ARTISTS AS
SELECT
    ARTIST_ID::VARCHAR(50)                  AS artist_id,
    INITCAP(TRIM(ARTIST_NAME))              AS artist_name,
    INITCAP(TRIM(PRIMARY_GENRE))            AS primary_genre,
    UPPER(TRIM(COUNTRY_OF_ORIGIN))          AS country_of_origin,
    TO_DATE(DEBUT_DATE, 'YYYY-MM-DD')       AS debut_date,
    UPPER(TRIM(LABEL_TYPE))                 AS label_type,   -- MAJOR | INDIE | INDEPENDENT
    CURRENT_TIMESTAMP()                     AS _loaded_at
FROM RAW.APPLE_MUSIC.ARTISTS
WHERE ARTIST_ID IS NOT NULL
;

-- =============================================================
-- staging/stg_tracks.sql
-- =============================================================

CREATE OR REPLACE TABLE STAGING.TRACKS AS
SELECT
    TRACK_ID::VARCHAR(50)                   AS track_id,
    ARTIST_ID::VARCHAR(50)                  AS artist_id,
    INITCAP(TRIM(TRACK_TITLE))              AS track_title,
    INITCAP(TRIM(ALBUM_TITLE))              AS album_title,
    TO_DATE(RELEASE_DATE, 'YYYY-MM-DD')     AS release_date,
    TRY_TO_NUMBER(DURATION_SECONDS)         AS duration_seconds,
    INITCAP(TRIM(GENRE))                    AS genre,
    UPPER(TRIM(EXPLICIT_FLAG))              AS explicit_flag,
    CURRENT_TIMESTAMP()                     AS _loaded_at
FROM RAW.APPLE_MUSIC.TRACKS
WHERE TRACK_ID IS NOT NULL
;
