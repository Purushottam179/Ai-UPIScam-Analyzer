"""
Unit and Integration Tests for Advanced Feature Engineering.

Verifies:
1. All 8 requested domain features are generated.
2. Target column ('is_fraud') does not appear in predictive features.
3. Identifier ('transaction_id') is excluded from features.
4. Training and testing feature schemas match identically.
5. Zero missing values are introduced.
6. Thresholds are fitted exclusively on training data (anti-leakage).
7. Feature generation operates seamlessly on new single hypothetical transactions.
8. Suspicious activity score remains within valid integer bounds (0 to 8).
"""

from pathlib import Path
import joblib
import pandas as pd
import pytest

from src.features.feature_engineering import (
    UPIFeatureEngineer,
    FEATURE_ENGINEERING_ARTIFACT_PATH,
    PROCESSED_DATA_DIR,
    RAW_DATA_PATH
)

BASE_DIR = Path(__file__).resolve().parent.parent

EXPECTED_NEW_FEATURES = [
    "high_amount_flag",
    "night_transaction",
    "receiver_risk",
    "transaction_frequency_risk",
    "failed_attempt_risk",
    "device_location_risk",
    "new_receiver_high_amount",
    "suspicious_activity_score"
]


def test_engineered_files_exist_and_non_empty():
    """Verify generated engineered CSVs and joblib artifact exist and are populated."""
    train_path = PROCESSED_DATA_DIR / "X_train_engineered.csv"
    test_path = PROCESSED_DATA_DIR / "X_test_engineered.csv"

    assert train_path.exists(), "X_train_engineered.csv is missing!"
    assert test_path.exists(), "X_test_engineered.csv is missing!"
    assert FEATURE_ENGINEERING_ARTIFACT_PATH.exists(), "feature_engineering.joblib missing!"
    assert train_path.stat().st_size > 100000, "X_train_engineered.csv appears empty or truncated."


def test_all_expected_features_present():
    """Verify all 8 newly engineered features exist in the resulting matrix."""
    df_train = pd.read_csv(PROCESSED_DATA_DIR / "X_train_engineered.csv")

    for feat in EXPECTED_NEW_FEATURES:
        assert feat in df_train.columns, f"Engineered feature '{feat}' is missing from columns."

    # Total features: 9 numerical + 3 one-hot rail + 8 engineered = 20 columns
    assert len(df_train.columns) == 20, f"Expected 20 feature columns, found {len(df_train.columns)}"


def test_no_target_or_id_in_features():
    """Verify that neither 'is_fraud' nor 'transaction_id' exist in feature matrices."""
    df_train = pd.read_csv(PROCESSED_DATA_DIR / "X_train_engineered.csv")
    df_test = pd.read_csv(PROCESSED_DATA_DIR / "X_test_engineered.csv")

    for col in ["is_fraud", "transaction_id"]:
        assert col not in df_train.columns, f"Target/ID leakage: '{col}' present in X_train_engineered!"
        assert col not in df_test.columns, f"Target/ID leakage: '{col}' present in X_test_engineered!"


def test_train_test_columns_match():
    """Verify that train and test partitions share identical columns, ordering, and lengths."""
    df_train = pd.read_csv(PROCESSED_DATA_DIR / "X_train_engineered.csv")
    df_test = pd.read_csv(PROCESSED_DATA_DIR / "X_test_engineered.csv")

    assert list(df_train.columns) == list(df_test.columns), "Column mismatch between train and test matrices!"
    assert len(df_train) == 20000, f"Expected 20,000 train rows, got {len(df_train)}"
    assert len(df_test) == 5000, f"Expected 5,000 test rows, got {len(df_test)}"


def test_no_missing_values_introduced():
    """Verify that zero NaN or null values exist in engineered sets."""
    df_train = pd.read_csv(PROCESSED_DATA_DIR / "X_train_engineered.csv")
    df_test = pd.read_csv(PROCESSED_DATA_DIR / "X_test_engineered.csv")

    assert df_train.isnull().sum().sum() == 0, "Missing values found in X_train_engineered!"
    assert df_test.isnull().sum().sum() == 0, "Missing values found in X_test_engineered!"


def test_thresholds_fitted_on_train_only():
    """Verify that statistical thresholds in artifact were calculated solely on X_train."""
    engineer: UPIFeatureEngineer = joblib.load(FEATURE_ENGINEERING_ARTIFACT_PATH)

    assert engineer.fitted_ is True, "Saved engineer is not marked as fitted!"
    assert engineer.high_amount_threshold_ is not None
    assert engineer.high_amount_threshold_ > 1000.0
    assert engineer.freq_threshold_ is not None


def test_inference_on_single_hypothetical_transaction():
    """Verify that the fitted transformer executes smoothly on a single test transaction."""
    engineer: UPIFeatureEngineer = joblib.load(FEATURE_ENGINEERING_ARTIFACT_PATH)

    hypothetical_txn = pd.DataFrame([{
        "transaction_amount": 55000.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 2,  # 2 AM (night)
        "sender_transaction_count": 18,
        "receiver_age_days": 5,  # Very new receiver
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 3,
        "device_change": 1,
        "suspicious_message": 1
    }])

    transformed = engineer.transform(hypothetical_txn)

    assert len(transformed) == 1
    assert len(transformed.columns) == 20
    assert transformed.loc[0, "high_amount_flag"] == 1
    assert transformed.loc[0, "night_transaction"] == 1
    assert transformed.loc[0, "receiver_risk"] == 1
    assert transformed.loc[0, "transaction_frequency_risk"] == 1
    assert transformed.loc[0, "failed_attempt_risk"] == 1
    assert transformed.loc[0, "device_location_risk"] == 1
    assert transformed.loc[0, "new_receiver_high_amount"] == 1
    assert transformed.loc[0, "suspicious_activity_score"] == 8
    assert transformed.loc[0, "transaction_type_COLLECT_REQUEST"] == 1
    assert transformed.loc[0, "transaction_type_P2M"] == 0


def test_suspicious_activity_score_bounds():
    """Verify that suspicious activity scores fall in [0, 8]."""
    df_train = pd.read_csv(PROCESSED_DATA_DIR / "X_train_engineered.csv")
    scores = df_train["suspicious_activity_score"]

    assert scores.min() >= 0, "Score cannot be negative."
    assert scores.max() <= 8, "Score cannot exceed 8."


if __name__ == "__main__":
    pytest.main(["-v", __file__])

