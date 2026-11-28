"""
Unit and Integration Tests for Exploratory Data Analysis (EDA) Module.

Verifies:
1. Data loading for EDA runs cleanly.
2. Overview statistics calculations match dataset reality.
3. Fraud pattern breakdowns are accurate.
4. Outlier detection operates within valid mathematical bounds.
5. All 10 high-resolution PNG charts are generated and non-empty.
6. EDA audit report is generated with required sections.
7. Plotly dashboard helpers return valid graph objects.
8. Graceful failure/handling on invalid or missing data.
"""

from pathlib import Path
import pandas as pd
import pytest

from src.analysis.eda import (
    load_dataset_for_eda,
    compute_overview_statistics,
    analyze_fraud_patterns,
    compute_correlations,
    detect_outliers_iqr,
    generate_all_visualizations,
    generate_eda_report,
    get_plotly_fraud_distribution,
    get_plotly_hourly_trend,
    get_plotly_type_breakdown
)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORT_PATH = BASE_DIR / "reports" / "eda_report.txt"

EXPECTED_CHARTS = [
    "01_fraud_distribution.png",
    "02_amount_distribution.png",
    "03_fraud_by_transaction_type.png",
    "04_fraud_by_hour.png",
    "05_amount_boxplot_by_fraud.png",
    "06_new_receiver_vs_fraud.png",
    "07_location_mismatch_vs_fraud.png",
    "08_device_change_vs_fraud.png",
    "09_failed_attempts_vs_fraud.png",
    "10_correlation_heatmap.png"
]


def test_load_dataset_for_eda():
    """Verify loading from raw path."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    assert not df.empty, "Loaded dataset is empty."
    assert len(df) == 25000, f"Expected 25,000 rows, got {len(df)}"


def test_compute_overview_statistics():
    """Verify statistical profiling dictionary."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    stats = compute_overview_statistics(df)

    assert stats["total_records"] == 25000
    assert stats["fraud_count"] == 1716
    assert stats["legit_count"] == 23284
    assert stats["fraud_percentage"] == 6.86
    assert stats["total_missing"] == 0
    assert stats["amount_stats"]["min"] == 5.0
    assert stats["amount_stats"]["max"] > 50000.0


def test_analyze_fraud_patterns():
    """Verify fraud patterns by type, hour, and binary indicators."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    patterns = analyze_fraud_patterns(df)

    assert "by_transaction_type" in patterns
    assert "COLLECT_REQUEST" in patterns["by_transaction_type"]
    collect_fraud_rate = patterns["by_transaction_type"]["COLLECT_REQUEST"]["fraud_rate"]
    assert collect_fraud_rate > 40.0, f"Expected collect request fraud > 40%, got {collect_fraud_rate}%"

    assert "binary_features" in patterns
    assert "suspicious_message" in patterns["binary_features"]
    msg_fraud_rate = patterns["binary_features"]["suspicious_message"][1]["fraud_rate"]
    assert msg_fraud_rate > 40.0, f"Expected message flag fraud > 40%, got {msg_fraud_rate}%"


def test_compute_correlations():
    """Verify Pearson correlation calculation."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    matrix, corrs = compute_correlations(df)

    assert "is_fraud" in matrix.columns
    assert "suspicious_message" in corrs.index
    assert corrs["suspicious_message"] > 0.3
    assert corrs["transaction_amount"] > 0.3


def test_detect_outliers_iqr():
    """Verify IQR calculation and fraud concentration among amount outliers."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    outliers = detect_outliers_iqr(df, "transaction_amount")

    assert outliers["column"] == "transaction_amount"
    assert outliers["total_outliers"] > 0
    assert outliers["outlier_fraud_percentage"] > outliers["outlier_fraud_count"] / len(df)


def test_all_10_visualizations_exist_and_valid():
    """Verify all 10 PNG charts were generated and have substantial non-zero size."""
    for chart_name in EXPECTED_CHARTS:
        chart_path = FIGURES_DIR / chart_name
        assert chart_path.exists(), f"Figure missing: {chart_name}"
        assert chart_path.stat().st_size > 10000, f"Figure too small / corrupt: {chart_name}"


def test_eda_report_content():
    """Verify eda_report.txt has required sections and true computed numbers."""
    assert REPORT_PATH.exists(), "EDA report file does not exist."
    content = REPORT_PATH.read_text(encoding="utf-8")

    assert "Total Transactions:           25,000" in content
    assert "Fraudulent Transactions (1):  1,716" in content
    assert "COLLECT_REQUEST" in content
    assert "suspicious_message" in content
    assert "LIMITATIONS & ETHICAL CONSIDERATIONS" in content


def test_plotly_dashboard_helpers():
    """Verify Plotly figure constructors return valid figures for Streamlit."""
    df = load_dataset_for_eda(RAW_DATA_PATH)
    fig_dist = get_plotly_fraud_distribution(df)
    fig_hour = get_plotly_hourly_trend(df)
    fig_type = get_plotly_type_breakdown(df)

    assert fig_dist is not None and hasattr(fig_dist, "to_json")
    assert fig_hour is not None and hasattr(fig_hour, "to_json")
    assert fig_type is not None and hasattr(fig_type, "to_json")


def test_graceful_missing_columns():
    """Verify function does not crash when non-target columns are missing."""
    mini_df = pd.DataFrame({
        "transaction_amount": [100.0, 2000.0],
        "is_fraud": [0, 1]
    })
    patterns = analyze_fraud_patterns(mini_df)
    assert isinstance(patterns, dict)
    stats = compute_overview_statistics(mini_df)
    assert stats["total_records"] == 2


if __name__ == "__main__":
    pytest.main(["-v", __file__])

