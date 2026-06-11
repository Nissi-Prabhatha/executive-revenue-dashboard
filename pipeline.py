"""
python/etl/pipeline.py
──────────────────────
Orchestrates the full ETL → mart build → quality check pipeline.

Steps:
  1. Pull raw data from Snowflake
  2. Run staging SQL
  3. Run mart SQL
  4. Validate row counts and revenue totals
  5. Export CSV snapshots for Tableau

Run:
    python -m python.etl.pipeline --env prod
"""

import os
import logging
import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

SNOWFLAKE_CFG = {
    "user":      os.getenv("SNOWFLAKE_USER"),
    "password":  os.getenv("SNOWFLAKE_PASSWORD"),
    "account":   os.getenv("SNOWFLAKE_ACCOUNT"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
    "database":  os.getenv("SNOWFLAKE_DATABASE"),
    "schema":    os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
}

EXPORT_DIR = Path("data/exports")


def get_conn():
    return snowflake.connector.connect(**SNOWFLAKE_CFG)


def run_sql_file(conn, path: str) -> None:
    """Execute a SQL file against Snowflake."""
    sql = Path(path).read_text()
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    cur = conn.cursor()
    for stmt in statements:
        if stmt.startswith("--") or not stmt:
            continue
        log.info(f"Running: {stmt[:80]}...")
        cur.execute(stmt)
    log.info(f"✅ {path} executed ({len(statements)} statements)")


def validate_mart(conn) -> dict:
    """
    Run data quality checks on the revenue mart.
    Returns a dict of check_name → {passed: bool, detail: str}
    """
    checks = {}
    cur = conn.cursor(snowflake.connector.DictCursor)

    # 1. Row count > 0
    cur.execute("SELECT COUNT(*) AS cnt FROM ANALYTICS.MART_REVENUE_SUMMARY")
    row_count = cur.fetchone()["CNT"]
    checks["row_count_gt_zero"] = {
        "passed":  row_count > 0,
        "detail": f"{row_count:,} rows"
    }

    # 2. No null transaction months
    cur.execute("""
        SELECT COUNT(*) AS cnt
        FROM ANALYTICS.MART_REVENUE_SUMMARY
        WHERE transaction_month IS NULL
    """)
    nulls = cur.fetchone()["CNT"]
    checks["no_null_months"] = {
        "passed":  nulls == 0,
        "detail": f"{nulls} null transaction_months"
    }

    # 3. Revenue totals non-negative
    cur.execute("""
        SELECT COUNT(*) AS cnt
        FROM ANALYTICS.MART_REVENUE_SUMMARY
        WHERE gross_revenue_usd < 0
    """)
    neg = cur.fetchone()["CNT"]
    checks["no_negative_revenue"] = {
        "passed":  neg == 0,
        "detail": f"{neg} rows with negative revenue"
    }

    # 4. Royalty margin sane (0–100%)
    cur.execute("""
        SELECT COUNT(*) AS cnt
        FROM ANALYTICS.MART_REVENUE_SUMMARY
        WHERE royalty_margin_pct NOT BETWEEN 0 AND 100
          AND royalty_margin_pct IS NOT NULL
    """)
    bad_margins = cur.fetchone()["CNT"]
    checks["royalty_margin_valid"] = {
        "passed":  bad_margins == 0,
        "detail": f"{bad_margins} rows with margin outside 0–100%"
    }

    # Summary
    all_passed = all(c["passed"] for c in checks.values())
    log.info(f"Quality checks: {'✅ ALL PASSED' if all_passed else '❌ FAILURES FOUND'}")
    for name, result in checks.items():
        icon = "✅" if result["passed"] else "❌"
        log.info(f"  {icon} {name}: {result['detail']}")

    return checks


def export_for_tableau(conn) -> None:
    """Export mart snapshots to CSV for Tableau Desktop / Tableau Server."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.today().strftime("%Y%m%d")

    exports = {
        "revenue_summary":    "SELECT * FROM ANALYTICS.MART_REVENUE_SUMMARY",
        "top_artists":        """
            SELECT artist_name, primary_genre, label_type,
                   SUM(gross_revenue_usd) AS total_revenue,
                   SUM(total_streams)     AS total_streams
            FROM ANALYTICS.MART_REVENUE_SUMMARY
            GROUP BY 1,2,3
            ORDER BY 4 DESC LIMIT 100
        """,
        "monthly_trend":      """
            SELECT transaction_month,
                   SUM(gross_revenue_usd)  AS revenue,
                   SUM(total_streams)      AS streams,
                   AVG(mom_revenue_pct)    AS avg_mom_pct
            FROM ANALYTICS.MART_REVENUE_SUMMARY
            GROUP BY 1 ORDER BY 1
        """,
        "territory_breakdown": """
            SELECT territory,
                   SUM(gross_revenue_usd) AS revenue,
                   SUM(total_streams)     AS streams
            FROM ANALYTICS.MART_REVENUE_SUMMARY
            GROUP BY 1 ORDER BY 2 DESC
        """,
    }

    for name, query in exports.items():
        df = pd.read_sql(query, conn)
        out = EXPORT_DIR / f"{name}_{today}.csv"
        df.to_csv(out, index=False)
        log.info(f"Exported {len(df):,} rows → {out}")


def run_pipeline(env: str = "dev") -> None:
    log.info(f"=== Executive Revenue Dashboard Pipeline [{env.upper()}] ===")
    conn = get_conn()

    try:
        # 1. Run staging
        log.info("Step 1/4: Running staging SQL...")
        run_sql_file(conn, "sql/staging/stg_royalty_transactions.sql")
        run_sql_file(conn, "sql/staging/stg_dimensions.sql")

        # 2. Build mart
        log.info("Step 2/4: Building revenue mart...")
        run_sql_file(conn, "sql/marts/mart_revenue_summary.sql")

        # 3. Validate
        log.info("Step 3/4: Running data quality checks...")
        checks = validate_mart(conn)
        failed = [k for k, v in checks.items() if not v["passed"]]
        if failed:
            raise ValueError(f"Quality checks failed: {failed}")

        # 4. Export
        log.info("Step 4/4: Exporting for Tableau...")
        export_for_tableau(conn)

        log.info("=== Pipeline complete ✅ ===")

    except Exception as e:
        log.error(f"Pipeline failed: {e}", exc_info=True)
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()
    run_pipeline(args.env)
