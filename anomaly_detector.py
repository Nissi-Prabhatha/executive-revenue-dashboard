"""
python/analysis/anomaly_detector.py
─────────────────────────────────────
Detects revenue anomalies in the mart using:
  - Z-score (statistical outlier detection)
  - IQR (interquartile range fencing)
  - Rolling mean deviation

Outputs a prioritised anomaly report CSV for exec review.

Run:
    python -m python.analysis.anomaly_detector
"""

import os
import logging
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

EXPORT_DIR = Path("data/exports")


# ── Load mart snapshot ────────────────────────────────────────────────────────

def load_data(source: str = "snowflake") -> pd.DataFrame:
    """
    Load revenue mart. Falls back to most recent CSV export
    if Snowflake is not available.
    """
    if source == "snowflake":
        try:
            import snowflake.connector
            conn = snowflake.connector.connect(
                user=os.getenv("SNOWFLAKE_USER"),
                password=os.getenv("SNOWFLAKE_PASSWORD"),
                account=os.getenv("SNOWFLAKE_ACCOUNT"),
                warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
                database=os.getenv("SNOWFLAKE_DATABASE"),
                schema=os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
            )
            query = "SELECT * FROM ANALYTICS.MART_REVENUE_SUMMARY"
            df = pd.read_sql(query, conn)
            conn.close()
            log.info(f"Loaded {len(df):,} rows from Snowflake")
            return df
        except Exception as e:
            log.warning(f"Snowflake unavailable ({e}), falling back to CSV")

    # Fallback: most recent CSV export
    csvs = sorted(EXPORT_DIR.glob("revenue_summary_*.csv"))
    if not csvs:
        raise FileNotFoundError("No data source available. Run pipeline.py first.")
    df = pd.read_csv(csvs[-1], parse_dates=["transaction_month"])
    log.info(f"Loaded {len(df):,} rows from {csvs[-1]}")
    return df


# ── Detection methods ─────────────────────────────────────────────────────────

def zscore_anomalies(df: pd.DataFrame, col: str = "gross_revenue_usd",
                     threshold: float = 3.0) -> pd.DataFrame:
    """Flag rows where the Z-score of revenue exceeds threshold."""
    mean = df[col].mean()
    std  = df[col].std()
    df["zscore"] = (df[col] - mean) / std
    return df[df["zscore"].abs() > threshold].copy()


def iqr_anomalies(df: pd.DataFrame, col: str = "gross_revenue_usd",
                  factor: float = 1.5) -> pd.DataFrame:
    """Flag rows outside IQR fences (Tukey method)."""
    q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
    iqr    = q3 - q1
    lower, upper = q1 - factor * iqr, q3 + factor * iqr
    return df[(df[col] < lower) | (df[col] > upper)].copy()


def rolling_deviation(df: pd.DataFrame, window: int = 3,
                      threshold_pct: float = 40.0) -> pd.DataFrame:
    """
    Flag revenue that deviates > threshold_pct from its rolling mean.
    Useful for time-series anomaly detection per artist.
    """
    df = df.sort_values("transaction_month")
    df["rolling_mean"] = (
        df.groupby(["artist_id", "territory"])["gross_revenue_usd"]
        .transform(lambda x: x.rolling(window, min_periods=1).mean().shift(1))
    )
    df["deviation_pct"] = (
        (df["gross_revenue_usd"] - df["rolling_mean"])
        / df["rolling_mean"].replace(0, np.nan) * 100
    )
    return df[df["deviation_pct"].abs() > threshold_pct].dropna(
        subset=["deviation_pct"]
    ).copy()


# ── Main ──────────────────────────────────────────────────────────────────────

def detect_anomalies() -> pd.DataFrame:
    df = load_data()

    log.info("Running Z-score detection...")
    zs = zscore_anomalies(df)
    log.info(f"  Z-score anomalies: {len(zs)}")

    log.info("Running IQR detection...")
    iq = iqr_anomalies(df)
    log.info(f"  IQR anomalies: {len(iq)}")

    log.info("Running rolling deviation detection...")
    rd = rolling_deviation(df)
    log.info(f"  Rolling deviation anomalies: {len(rd)}")

    # Combine — label each with detection method
    zs["detection_method"] = "zscore"
    iq["detection_method"] = "iqr"
    rd["detection_method"] = "rolling_deviation"

    cols = [
        "transaction_month", "artist_name", "track_title", "territory",
        "stream_type", "gross_revenue_usd", "prev_month_revenue",
        "mom_revenue_pct", "detection_method"
    ]
    available = [c for c in cols if c in df.columns]

    combined = pd.concat([
        zs[available + ["detection_method"]],
        iq[available + ["detection_method"]],
        rd[available + ["detection_method"]],
    ]).drop_duplicates(subset=["transaction_month", "artist_name",
                               "track_title", "territory"])

    # Priority score: abs(mom_pct) + zscore contribution
    if "mom_revenue_pct" in combined.columns:
        combined["priority_score"] = combined["mom_revenue_pct"].abs().fillna(0)
        combined = combined.sort_values("priority_score", ascending=False)

    # Export
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.today().strftime("%Y%m%d")
    out = EXPORT_DIR / f"anomaly_report_{today}.csv"
    combined.to_csv(out, index=False)
    log.info(f"Anomaly report: {len(combined)} flags → {out}")

    return combined


if __name__ == "__main__":
    anomalies = detect_anomalies()
    print(f"\n{'='*60}")
    print(f"Total anomalies flagged: {len(anomalies)}")
    print(anomalies.head(10).to_string(index=False))
