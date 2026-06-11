-- =============================================================
-- marts/mart_revenue_summary.sql
-- Executive Revenue Mart
-- Grain: one row per track × month × territory × stream_type
-- Used by: Tableau executive dashboard, Python anomaly detector
-- =============================================================

CREATE OR REPLACE TABLE ANALYTICS.MART_REVENUE_SUMMARY AS

WITH
-- ── Base transactions ──────────────────────────────────────
base AS (
    SELECT
        t.transaction_month,
        t.transaction_quarter,
        t.transaction_year,
        t.track_id,
        t.artist_id,
        t.territory,
        t.stream_type,
        t.genre,
        t.device_type,
        SUM(t.gross_revenue_usd)    AS gross_revenue_usd,
        SUM(t.net_revenue_usd)      AS net_revenue_usd,
        SUM(t.royalty_amount_usd)   AS royalty_amount_usd,
        SUM(t.stream_count)         AS total_streams,
        SUM(t.download_count)       AS total_downloads,
        COUNT(t.transaction_id)     AS transaction_count
    FROM STAGING.ROYALTY_TRANSACTIONS t
    GROUP BY 1,2,3,4,5,6,7,8,9
),

-- ── Join dimensions ────────────────────────────────────────
enriched AS (
    SELECT
        b.*,
        a.artist_name,
        a.primary_genre         AS artist_genre,
        a.country_of_origin,
        a.label_type,
        tr.track_title,
        tr.album_title,
        tr.release_date,
        tr.duration_seconds
    FROM base b
    LEFT JOIN STAGING.ARTISTS  a  ON b.artist_id = a.artist_id
    LEFT JOIN STAGING.TRACKS   tr ON b.track_id  = tr.track_id
),

-- ── Previous period for MoM / QoQ calculations ────────────
with_prev AS (
    SELECT
        e.*,
        LAG(e.gross_revenue_usd) OVER (
            PARTITION BY e.track_id, e.territory, e.stream_type
            ORDER BY e.transaction_month
        ) AS prev_month_revenue,

        LAG(e.gross_revenue_usd) OVER (
            PARTITION BY e.track_id, e.territory, e.stream_type
            ORDER BY e.transaction_quarter
        ) AS prev_quarter_revenue,

        LAG(e.total_streams) OVER (
            PARTITION BY e.track_id, e.territory, e.stream_type
            ORDER BY e.transaction_month
        ) AS prev_month_streams
    FROM enriched e
),

-- ── Final with derived metrics ─────────────────────────────
final AS (
    SELECT
        wp.*,

        -- Revenue per stream (monetisation efficiency)
        CASE
            WHEN wp.total_streams > 0
            THEN ROUND(wp.gross_revenue_usd / wp.total_streams, 8)
        END                                             AS revenue_per_stream,

        -- Month-over-Month growth %
        CASE
            WHEN wp.prev_month_revenue > 0
            THEN ROUND(
                (wp.gross_revenue_usd - wp.prev_month_revenue)
                / wp.prev_month_revenue * 100, 2
            )
        END                                             AS mom_revenue_pct,

        -- Stream growth MoM
        CASE
            WHEN wp.prev_month_streams > 0
            THEN ROUND(
                (wp.total_streams - wp.prev_month_streams)
                / wp.prev_month_streams * 100, 2
            )
        END                                             AS mom_stream_pct,

        -- Royalty margin
        CASE
            WHEN wp.gross_revenue_usd > 0
            THEN ROUND(wp.royalty_amount_usd / wp.gross_revenue_usd * 100, 2)
        END                                             AS royalty_margin_pct,

        -- Revenue tier (for exec segmentation)
        CASE
            WHEN wp.gross_revenue_usd >= 100000 THEN 'PLATINUM'
            WHEN wp.gross_revenue_usd >= 10000  THEN 'GOLD'
            WHEN wp.gross_revenue_usd >= 1000   THEN 'SILVER'
            ELSE                                     'BRONZE'
        END                                             AS revenue_tier,

        -- Audit
        CURRENT_TIMESTAMP()                             AS _mart_built_at

    FROM with_prev wp
)

SELECT * FROM final
ORDER BY transaction_month DESC, gross_revenue_usd DESC
;

-- ── Validation queries ────────────────────────────────────────
-- Run these after each build to verify mart integrity

-- 1. No null artist names on joined rows
-- SELECT COUNT(*) FROM ANALYTICS.MART_REVENUE_SUMMARY WHERE artist_name IS NULL;

-- 2. Revenue totals match staging
-- SELECT SUM(gross_revenue_usd) FROM ANALYTICS.MART_REVENUE_SUMMARY;
-- SELECT SUM(gross_revenue_usd) FROM STAGING.ROYALTY_TRANSACTIONS;

-- 3. MoM outliers (>50% swing) — flag for business review
-- SELECT * FROM ANALYTICS.MART_REVENUE_SUMMARY
-- WHERE ABS(mom_revenue_pct) > 50
-- ORDER BY ABS(mom_revenue_pct) DESC;
