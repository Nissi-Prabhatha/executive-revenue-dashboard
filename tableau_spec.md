# Tableau Dashboard Specification
## Executive Revenue Intelligence — Apple Music Royalties

This document describes the Tableau workbook structure for the
Executive Revenue Dashboard, designed for non-technical stakeholders
and financial leadership.

---

## Dashboard Pages

### 1. Executive Summary (Overview)
**Audience:** VP / Director level  
**Refresh:** Daily  

| Tile | Chart Type | Source Query | KPI |
|------|-----------|-------------|-----|
| Total Revenue (QTD) | Big Number | exec_kpi_queries.sql — KPI 1 | Gross Revenue |
| QoQ Growth % | Big Number + delta | KPI 1 | Revenue trend |
| Total Royalties | Big Number | KPI 1 | Royalty liability |
| Active Artists | Big Number | KPI 1 | Catalog health |
| Monthly Trend | Dual-axis line + bar | KPI 4 | Revenue + MoM % |
| Revenue by Territory | Filled Map | KPI 3 | Geo distribution |
| Stream Mix | Donut Chart | KPI 5 | PAID/FREE/RADIO |

---

### 2. Artist Deep-Dive
**Audience:** Label relations, A&R  

| Tile | Chart Type | Source |
|------|-----------|--------|
| Top 10 Artists | Horizontal bar | KPI 2 |
| Artist Revenue Over Time | Line (filtered) | mart |
| Artist Revenue Tier | Color-coded table | KPI 8 |
| Revenue per Stream | Scatter | mart |

**Filters:** Artist, Genre, Label Type, Territory, Date Range

---

### 3. Anomaly Monitor
**Audience:** Data team, Finance  

| Tile | Chart Type | Source |
|------|-----------|--------|
| Revenue Spikes | Red-flagged table | KPI 7 / anomaly_report.csv |
| Revenue Drops | Amber-flagged table | KPI 7 |
| Anomaly Count by Month | Bar chart | anomaly_detector.py output |

**Alert logic:** Any artist/track with MoM swing > 30% is surfaced here.

---

### 4. Genre Performance
**Audience:** Content strategy  

| Tile | Chart Type | Source |
|------|-----------|--------|
| Genre Revenue Share | Treemap | KPI 6 |
| Genre Growth Trend | Line | mart grouped by genre |
| Rev per Stream by Genre | Bar | KPI 6 |

---

## Data Connections

| Connection | Type | Refresh |
|-----------|------|---------|
| `ANALYTICS.MART_REVENUE_SUMMARY` | Snowflake live | Daily 6am ET |
| `revenue_summary_YYYYMMDD.csv` | Extract | On pipeline run |
| `anomaly_report_YYYYMMDD.csv` | Extract | On pipeline run |

---

## Calculated Fields (Tableau)

```
// QoQ Revenue Growth
([Revenue This Quarter] - [Revenue Last Quarter]) 
/ [Revenue Last Quarter] * 100

// Rolling 3M Average Revenue
WINDOW_AVG(SUM([gross_revenue_usd]), -2, 0)

// Revenue Tier Color (for conditional formatting)
IF [revenue_tier] = "PLATINUM" THEN "#3b82f6"
ELSEIF [revenue_tier] = "GOLD"  THEN "#f59e0b"
ELSEIF [revenue_tier] = "SILVER" THEN "#94a3b8"
ELSE "#14b8a6" END
```

---

## Published Version

The Tableau workbook (`.twbx`) is available internally.  
For this GitHub repo, all underlying SQL and Python code is open-sourced.
The Plotly charts in `docs/` serve as interactive equivalents.
