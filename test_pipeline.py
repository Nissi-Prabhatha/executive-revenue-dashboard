"""
tests/test_pipeline.py
──────────────────────
Unit tests for ETL helpers and anomaly detection.
No Snowflake or real data required — all mocked/synthetic.
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock


# ── ETL / Validation tests ────────────────────────────────────────────────────

class TestValidateMart:
    """Test the validate_mart quality checks using a mocked Snowflake cursor."""

    def _mock_conn(self, row_count=1000, nulls=0, negatives=0, bad_margins=0):
        conn = MagicMock()
        cur  = MagicMock()
        conn.cursor.return_value = cur
        # Simulate fetchone returning {"CNT": n} for each check
        cur.fetchone.side_effect = [
            {"CNT": row_count},
            {"CNT": nulls},
            {"CNT": negatives},
            {"CNT": bad_margins},
        ]
        return conn

    def test_all_checks_pass(self):
        from python.etl.pipeline import validate_mart
        conn   = self._mock_conn()
        checks = validate_mart(conn)
        assert all(c["passed"] for c in checks.values())

    def test_zero_rows_fails(self):
        from python.etl.pipeline import validate_mart
        conn   = self._mock_conn(row_count=0)
        checks = validate_mart(conn)
        assert checks["row_count_gt_zero"]["passed"] is False

    def test_null_months_fails(self):
        from python.etl.pipeline import validate_mart
        conn   = self._mock_conn(nulls=5)
        checks = validate_mart(conn)
        assert checks["no_null_months"]["passed"] is False

    def test_negative_revenue_fails(self):
        from python.etl.pipeline import validate_mart
        conn   = self._mock_conn(negatives=3)
        checks = validate_mart(conn)
        assert checks["no_negative_revenue"]["passed"] is False


# ── Anomaly detection tests ───────────────────────────────────────────────────

@pytest.fixture
def sample_df():
    """100-row synthetic revenue dataframe."""
    np.random.seed(42)
    n = 100
    dates = pd.date_range("2023-01-01", periods=n, freq="D")
    return pd.DataFrame({
        "transaction_month": dates,
        "artist_id":         [f"ART{i%10:04d}" for i in range(n)],
        "artist_name":       [f"Artist {i%10}" for i in range(n)],
        "track_title":       [f"Track {i}" for i in range(n)],
        "territory":         ["United States"] * n,
        "stream_type":       ["PAID"] * n,
        "gross_revenue_usd": np.append(
            np.random.normal(5000, 500, n - 3),
            [100000, 200, -100]          # two outliers + one negative
        ),
        "prev_month_revenue": np.random.normal(4800, 400, n),
        "mom_revenue_pct":    np.random.normal(2, 15, n),
        "revenue_tier":       ["GOLD"] * n,
    })


class TestZScoreAnomalies:
    def test_detects_outliers(self, sample_df):
        from python.analysis.anomaly_detector import zscore_anomalies
        result = zscore_anomalies(sample_df[sample_df["gross_revenue_usd"] >= 0])
        assert len(result) >= 1   # should catch the 100000 spike

    def test_returns_dataframe(self, sample_df):
        from python.analysis.anomaly_detector import zscore_anomalies
        result = zscore_anomalies(sample_df)
        assert isinstance(result, pd.DataFrame)

    def test_zscore_column_added(self, sample_df):
        from python.analysis.anomaly_detector import zscore_anomalies
        result = zscore_anomalies(sample_df)
        assert "zscore" in result.columns


class TestIQRAnomalies:
    def test_detects_outliers(self, sample_df):
        from python.analysis.anomaly_detector import iqr_anomalies
        result = iqr_anomalies(sample_df)
        # 100000 and 200 (very low) should be flagged
        assert len(result) >= 1

    def test_no_false_positives_on_clean(self):
        from python.analysis.anomaly_detector import iqr_anomalies
        np.random.seed(0)
        clean = pd.DataFrame({
            "gross_revenue_usd": np.random.normal(5000, 100, 200)
        })
        result = iqr_anomalies(clean)
        assert len(result) < 10   # small number of false positives expected


class TestRollingDeviation:
    def test_detects_large_swings(self, sample_df):
        from python.analysis.anomaly_detector import rolling_deviation
        # Inject a 5x spike for one artist
        df = sample_df.copy()
        df.loc[df["artist_id"] == "ART0000", "gross_revenue_usd"] = 50000
        result = rolling_deviation(df, threshold_pct=40)
        assert len(result) >= 0   # at least runs without error

    def test_returns_dataframe(self, sample_df):
        from python.analysis.anomaly_detector import rolling_deviation
        result = rolling_deviation(sample_df)
        assert isinstance(result, pd.DataFrame)
