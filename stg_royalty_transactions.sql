-- =============================================================
-- staging/stg_royalty_transactions.sql
-- Staging layer: clean + type-cast raw Apple Music royalty data
-- Loads from: RAW.APPLE_MUSIC.ROYALTY_TRANSACTIONS
-- Target:     STAGING.ROYALTY_TRANSACTIONS
-- =============================================================

CREATE OR REPLACE TABLE STAGING.ROYALTY_TRANSACTIONS AS

SELECT
    -- Keys
    TRANSACTION_ID::VARCHAR(50)                         AS transaction_id,
    TRACK_ID::VARCHAR(50)                               AS track_id,
    ARTIST_ID::VARCHAR(50)                              AS artist_id,
    LABEL_ID::VARCHAR(50)                               AS label_id,

    -- Dates
    TO_DATE(TRANSACTION_DATE, 'YYYY-MM-DD')             AS transaction_date,
    DATE_TRUNC('month', TO_DATE(TRANSACTION_DATE))      AS transaction_month,
    DATE_TRUNC('quarter', TO_DATE(TRANSACTION_DATE))    AS transaction_quarter,
    YEAR(TO_DATE(TRANSACTION_DATE))                     AS transaction_year,

    -- Revenue
    TRY_TO_DECIMAL(GROSS_REVENUE, 18, 6)                AS gross_revenue_usd,
    TRY_TO_DECIMAL(NET_REVENUE, 18, 6)                  AS net_revenue_usd,
    TRY_TO_DECIMAL(ROYALTY_RATE, 10, 6)                 AS royalty_rate,
    TRY_TO_DECIMAL(ROYALTY_AMOUNT, 18, 6)               AS royalty_amount_usd,

    -- Dimensions
    UPPER(TRIM(TERRITORY))                              AS territory,
    UPPER(TRIM(STREAM_TYPE))                            AS stream_type,   -- PAID | FREE | RADIO
    UPPER(TRIM(DEVICE_TYPE))                            AS device_type,
    INITCAP(TRIM(GENRE))                                AS genre,

    -- Stream counts
    TRY_TO_NUMBER(STREAM_COUNT)                         AS stream_count,
    TRY_TO_NUMBER(DOWNLOAD_COUNT)                       AS download_count,

    -- Audit
    CURRENT_TIMESTAMP()                                 AS _loaded_at,
    '{{ invocation_id }}'                               AS _dbt_run_id

FROM RAW.APPLE_MUSIC.ROYALTY_TRANSACTIONS

WHERE
    -- Quality gates
    TRANSACTION_ID IS NOT NULL
    AND TRANSACTION_DATE IS NOT NULL
    AND TRY_TO_DECIMAL(GROSS_REVENUE, 18, 6) IS NOT NULL
    AND TRY_TO_DECIMAL(GROSS_REVENUE, 18, 6) >= 0     -- no negative revenue in staging
    AND TRANSACTION_DATE >= '2020-01-01'              -- data completeness threshold
;

-- ── Row count audit ───────────────────────────────────────────
SELECT
    'stg_royalty_transactions'              AS table_name,
    COUNT(*)                                AS total_rows,
    COUNT(DISTINCT transaction_id)          AS unique_transactions,
    COUNT(DISTINCT track_id)                AS unique_tracks,
    MIN(transaction_date)                   AS earliest_date,
    MAX(transaction_date)                   AS latest_date,
    SUM(gross_revenue_usd)                  AS total_gross_revenue,
    SUM(royalty_amount_usd)                 AS total_royalties
FROM STAGING.ROYALTY_TRANSACTIONS;
