-- =============================================================
-- reports/exec_kpi_queries.sql
-- Executive KPI queries powering the Tableau dashboard
-- Each query = one dashboard tile or chart
-- =============================================================


-- ── KPI 1: Total Revenue This Quarter vs Last Quarter ────────
SELECT
    transaction_quarter,
    transaction_year,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_gross_revenue,
    ROUND(SUM(net_revenue_usd), 2)              AS total_net_revenue,
    ROUND(SUM(royalty_amount_usd), 2)           AS total_royalties,
    SUM(total_streams)                          AS total_streams,
    ROUND(AVG(royalty_margin_pct), 2)           AS avg_royalty_margin_pct,
    COUNT(DISTINCT artist_id)                   AS active_artists,
    COUNT(DISTINCT track_id)                    AS active_tracks
FROM ANALYTICS.MART_REVENUE_SUMMARY
GROUP BY 1, 2
ORDER BY 2 DESC, 1 DESC
;


-- ── KPI 2: Top 10 Revenue-Generating Artists (Rolling 12M) ───
SELECT
    artist_name,
    primary_genre,
    label_type,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_revenue_12m,
    SUM(total_streams)                          AS total_streams_12m,
    ROUND(SUM(royalty_amount_usd), 2)           AS total_royalties_12m,
    ROUND(AVG(revenue_per_stream), 8)           AS avg_rev_per_stream,
    COUNT(DISTINCT track_id)                    AS active_tracks
FROM ANALYTICS.MART_REVENUE_SUMMARY
WHERE transaction_month >= DATEADD(month, -12, CURRENT_DATE())
GROUP BY 1, 2, 3
ORDER BY total_revenue_12m DESC
LIMIT 10
;


-- ── KPI 3: Revenue by Territory (for geo heat map) ───────────
SELECT
    territory,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_revenue,
    SUM(total_streams)                          AS total_streams,
    ROUND(
        SUM(gross_revenue_usd)
        / SUM(SUM(gross_revenue_usd)) OVER () * 100
    , 2)                                        AS revenue_share_pct,
    COUNT(DISTINCT artist_id)                   AS artist_count
FROM ANALYTICS.MART_REVENUE_SUMMARY
WHERE transaction_year = YEAR(CURRENT_DATE())
GROUP BY 1
ORDER BY total_revenue DESC
;


-- ── KPI 4: Monthly Revenue Trend with MoM Delta ──────────────
SELECT
    transaction_month,
    ROUND(SUM(gross_revenue_usd), 2)            AS monthly_revenue,
    SUM(total_streams)                          AS monthly_streams,
    ROUND(AVG(mom_revenue_pct), 2)              AS avg_mom_growth_pct,

    -- Rolling 3-month average (smoothed trend)
    ROUND(AVG(SUM(gross_revenue_usd)) OVER (
        ORDER BY transaction_month
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2)                                       AS rolling_3m_avg_revenue

FROM ANALYTICS.MART_REVENUE_SUMMARY
GROUP BY 1
ORDER BY 1
;


-- ── KPI 5: Stream Type Revenue Mix ───────────────────────────
SELECT
    stream_type,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_revenue,
    SUM(total_streams)                          AS total_streams,
    ROUND(AVG(revenue_per_stream), 8)           AS avg_rev_per_stream,
    ROUND(
        SUM(gross_revenue_usd)
        / SUM(SUM(gross_revenue_usd)) OVER () * 100
    , 2)                                        AS revenue_share_pct
FROM ANALYTICS.MART_REVENUE_SUMMARY
GROUP BY 1
ORDER BY total_revenue DESC
;


-- ── KPI 6: Genre Performance ─────────────────────────────────
SELECT
    genre,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_revenue,
    SUM(total_streams)                          AS total_streams,
    COUNT(DISTINCT artist_id)                   AS artist_count,
    ROUND(SUM(gross_revenue_usd) / NULLIF(SUM(total_streams), 0), 8)
                                                AS rev_per_stream,
    ROUND(AVG(mom_revenue_pct), 2)              AS avg_mom_pct
FROM ANALYTICS.MART_REVENUE_SUMMARY
WHERE transaction_year = YEAR(CURRENT_DATE())
GROUP BY 1
ORDER BY total_revenue DESC
;


-- ── KPI 7: Revenue Anomalies — MoM swings > 30% ──────────────
SELECT
    transaction_month,
    artist_name,
    track_title,
    territory,
    ROUND(gross_revenue_usd, 2)                 AS current_revenue,
    ROUND(prev_month_revenue, 2)                AS prior_revenue,
    ROUND(mom_revenue_pct, 2)                   AS mom_pct_change,
    CASE
        WHEN mom_revenue_pct > 30  THEN 'SPIKE'
        WHEN mom_revenue_pct < -30 THEN 'DROP'
    END                                         AS anomaly_type
FROM ANALYTICS.MART_REVENUE_SUMMARY
WHERE ABS(mom_revenue_pct) > 30
  AND prev_month_revenue IS NOT NULL
  AND gross_revenue_usd > 1000                  -- filter noise
ORDER BY ABS(mom_revenue_pct) DESC
LIMIT 50
;


-- ── KPI 8: Revenue Tier Distribution ─────────────────────────
SELECT
    revenue_tier,
    COUNT(DISTINCT artist_id)                   AS artist_count,
    COUNT(DISTINCT track_id)                    AS track_count,
    ROUND(SUM(gross_revenue_usd), 2)            AS total_revenue,
    ROUND(
        SUM(gross_revenue_usd)
        / SUM(SUM(gross_revenue_usd)) OVER () * 100
    , 2)                                        AS pct_of_total
FROM ANALYTICS.MART_REVENUE_SUMMARY
WHERE transaction_year = YEAR(CURRENT_DATE())
GROUP BY 1
ORDER BY
    CASE revenue_tier
        WHEN 'PLATINUM' THEN 1
        WHEN 'GOLD'     THEN 2
        WHEN 'SILVER'   THEN 3
        ELSE                 4
    END
;
