# 📊 Executive Revenue Dashboard

> **Snowflake · SQL · Python · Plotly · Tableau · Pandas**  
> End-to-end analytics pipeline powering executive revenue intelligence for Apple Music royalties

---

## What This Does

This project delivers **executive-ready revenue KPIs and anomaly alerts** over Apple Music royalty and streaming data — transforming raw transaction records into trusted insights for financial leadership, label relations teams, and content strategy.

Built on the **same data architecture** used during my work on Apple Music revenue pipelines at TCS, this project covers the full analytics engineering stack: staging → mart → KPI queries → anomaly detection → visualisation.

```
Raw Snowflake Data  →  Staging SQL  →  Revenue Mart  →  KPI Queries
                                                              │
                                        ┌─────────────────────┤
                                        │                     │
                              Tableau Dashboard        Anomaly Alerts
                              (8 KPI tiles)            (Z-score + IQR)
```

---

## Architecture

```
snowflake (RAW layer)
    │
    ▼
sql/staging/
    ├── stg_royalty_transactions.sql   # Clean + type-cast raw data
    └── stg_dimensions.sql             # Artist + track dimensions
    │
    ▼
sql/marts/
    └── mart_revenue_summary.sql       # Grain: track × month × territory
                                       # Adds: MoM growth, royalty margin,
                                       #       revenue_per_stream, tiers
    │
    ├── sql/reports/exec_kpi_queries.sql   # 8 KPI queries → Tableau tiles
    │
    ├── python/etl/pipeline.py             # Orchestrates staging → mart → export
    ├── python/analysis/anomaly_detector.py # Z-score + IQR + rolling deviation
    └── python/viz/revenue_charts.py        # Plotly interactive charts
```

---

## Key Technical Decisions

| Decision | Why |
|----------|-----|
| **Separate staging layer** | Raw data is never transformed in place — reproducible, auditable |
| **Window functions for MoM/QoQ** | `LAG()` over `PARTITION BY track_id, territory` for accurate period comparisons |
| **Revenue tier classification** | Platinum/Gold/Silver/Bronze segmentation for exec storytelling |
| **Three anomaly methods** | Z-score (statistical), IQR (fence-based), rolling mean deviation — different failure modes caught by each |
| **temperature=0 on LLM summaries** | Deterministic outputs when generating narrative KPI descriptions |
| **CSV export layer** | Tableau extracts from CSVs for stability; live Snowflake connection available for real-time |

---

## Technical Challenge

> *Bridging the gap between raw royalty data and non-technical executive decision-making without losing analytical depth.*

Financial leaders need instant answers like *"Which markets are declining?"* without SQL. Data teams need trust signals — no surprises from stale or dirty data.

**Solution:**
1. **Mart design** includes pre-computed `mom_revenue_pct`, `royalty_margin_pct`, and `revenue_tier` — so Tableau can display KPIs without further calculation
2. **Anomaly detector** runs three independent methods and union-deduplicates — catches different failure modes (spike vs. gradual drift vs. statistical outlier)
3. **Quality gates in staging** ensure negative revenue, null dates, and bad type casts never reach the mart
4. **Tableau spec** (`dashboards/tableau_spec.md`) maps each SQL query to a specific dashboard tile so any engineer can rebuild the workbook from scratch

---

## Project Structure

```
executive-revenue-dashboard/
├── sql/
│   ├── staging/
│   │   ├── stg_royalty_transactions.sql
│   │   └── stg_dimensions.sql
│   ├── marts/
│   │   └── mart_revenue_summary.sql
│   └── reports/
│       └── exec_kpi_queries.sql         # 8 KPI tiles
├── python/
│   ├── etl/pipeline.py                  # Full pipeline orchestration
│   ├── analysis/anomaly_detector.py     # Revenue anomaly detection
│   └── viz/revenue_charts.py            # Plotly chart generation
├── dashboards/
│   └── tableau_spec.md                  # Dashboard rebuild guide
├── data/sample/
│   └── generate_sample_data.py          # 50k synthetic transactions
├── tests/
│   └── test_pipeline.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Quickstart

### 1. Install
```bash
git clone https://github.com/Nissi-Prabhatha/executive-revenue-dashboard.git
cd executive-revenue-dashboard
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Generate sample data (no Snowflake needed)
```bash
python data/sample/generate_sample_data.py
# Creates: royalty_transactions.csv, artists.csv, tracks.csv
```

### 3. Run anomaly detection on sample data
```bash
python -m python.analysis.anomaly_detector
# Outputs: data/exports/anomaly_report_YYYYMMDD.csv
```

### 4. Generate Plotly charts
```bash
python -m python.viz.revenue_charts
# Opens 5 interactive charts in browser
# Saves to docs/
```

### 5. With Snowflake — run full pipeline
```bash
cp .env.example .env        # fill in credentials
python -m python.etl.pipeline --env prod
```

### 6. Run tests
```bash
pytest tests/ -v
```

---

## KPI Queries Summary

| # | Query | Dashboard Tile |
|---|-------|---------------|
| 1 | Quarterly revenue vs prior quarter | Executive summary header |
| 2 | Top 10 artists (rolling 12M) | Artist leaderboard |
| 3 | Revenue by territory | Geo heat map |
| 4 | Monthly trend + MoM delta | Trend line chart |
| 5 | Stream type revenue mix | PAID/FREE/RADIO donut |
| 6 | Genre performance | Treemap |
| 7 | Anomaly flags (MoM > 30%) | Alert table |
| 8 | Revenue tier distribution | Stacked bar by month |

---

## Impact

This analytics architecture (and the thinking behind it) directly informed my work on **Apple Music GBI PX4 financial reporting pipelines** at TCS, where:
- Revenue pipelines processed **10M+ transactions/day**
- Anomaly detection prevented data quality issues from reaching executive reports
- Dashboard delivery reduced analyst response time for ad-hoc revenue questions

---

## Skills Demonstrated

`SQL` `Snowflake` `Window Functions` `dbt patterns` `Python` `Pandas` `NumPy`  
`Plotly` `Tableau` `Anomaly Detection` `ETL Orchestration` `Data Quality` `Analytics Engineering`

---

*Built by [Prabhatha Nissi Guntur](https://www.linkedin.com/in/prabhatha-nissi-guntur/) · [Portfolio](https://nissi-prabhatha.github.io/portfolio/)*
