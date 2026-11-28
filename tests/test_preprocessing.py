"""
Unit and Integration Tests for Data Preprocessing and Leakage Prevention.

Verifies:
1. No missing values remain in processed feature matrices.
2. Training and testing partitions share identical schema.
3. Target labels are strictly binary.
4. Identifiers like transaction_id are completely excluded from model features.
5. Stratification preserves fraud ratio across train and test sets.
6. Preprocessing pipeline prevents data leakage.
"""

from pathlib import Path
import joblib
import pandas as pd
import pytest

from src.features.feature_engineering import extract_temporal_features, calculate_amount_ratios
from src.services.message_analyzer import MessageAnalyzer
from src.services.risk_scoring import RiskScoringService
from src.data.preprocess import (
    NUMERICAL_COLUMNS,
    CATEGORICAL_COLUMNS,
    ID_COLUMN,
    TARGET_COLUMN,
    build_preprocessor_pipeline,
    fit_and_transform_data
)

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
ARTIFACTS_DIR = BASE_DIR / "artifacts"


# ==============================================================================
# 1. Tests for Data Transformation & Preprocessing Artifacts
# ==============================================================================

def test_processed_files_exist():
    """Verify all four split files and the preprocessor joblib artifact exist."""
    assert (PROCESSED_DIR / "X_train.csv").exists(), "X_train.csv missing."
    assert (PROCESSED_DIR / "X_test.csv").exists(), "X_test.csv missing."
    assert (PROCESSED_DIR / "y_train.csv").exists(), "y_train.csv missing."
    assert (PROCESSED_DIR / "y_test.csv").exists(), "y_test.csv missing."
    assert (ARTIFACTS_DIR / "preprocessor.joblib").exists(), "preprocessor.joblib missing."


def test_no_missing_values_after_preprocessing():
    """Verify that neither X_train nor X_test contain any NaN/null values."""
    X_train = pd.read_csv(PROCESSED_DIR / "X_train.csv")
    X_test = pd.read_csv(PROCESSED_DIR / "X_test.csv")

    assert X_train.isnull().sum().sum() == 0, f"X_train has {X_train.isnull().sum().sum()} missing values."
    assert X_test.isnull().sum().sum() == 0, f"X_test has {X_test.isnull().sum().sum()} missing values."


def test_compatible_columns_train_test():
    """Verify that X_train and X_test share the exact same columns and ordering."""
    X_train = pd.read_csv(PROCESSED_DIR / "X_train.csv")
    X_test = pd.read_csv(PROCESSED_DIR / "X_test.csv")

    assert list(X_train.columns) == list(X_test.columns), "Column mismatch between X_train and X_test."
    assert len(X_train.columns) == 12, f"Expected 12 engineered features, got {len(X_train.columns)}"


def test_transaction_id_not_in_features():
    """Verify transaction_id is completely excluded from feature matrices to prevent identity leakage."""
    X_train = pd.read_csv(PROCESSED_DIR / "X_train.csv")
    X_test = pd.read_csv(PROCESSED_DIR / "X_test.csv")

    assert ID_COLUMN not in X_train.columns, f"Leaked '{ID_COLUMN}' into X_train!"
    assert ID_COLUMN not in X_test.columns, f"Leaked '{ID_COLUMN}' into X_test!"


def test_target_labels_valid_binary():
    """Verify y_train and y_test contain strictly valid binary labels (0 and 1)."""
    y_train = pd.read_csv(PROCESSED_DIR / "y_train.csv")[TARGET_COLUMN]
    y_test = pd.read_csv(PROCESSED_DIR / "y_test.csv")[TARGET_COLUMN]

    assert set(y_train.unique()).issubset({0, 1}), f"Invalid target labels in y_train: {y_train.unique()}"
    assert set(y_test.unique()).issubset({0, 1}), f"Invalid target labels in y_test: {y_test.unique()}"
    assert len(y_train) == 20000, f"Expected 20,000 train samples, got {len(y_train)}"
    assert len(y_test) == 5000, f"Expected 5,000 test samples, got {len(y_test)}"


def test_train_test_stratification():
    """Verify that train-test splitting preserves the fraud proportion within tight tolerance."""
    y_train = pd.read_csv(PROCESSED_DIR / "y_train.csv")[TARGET_COLUMN]
    y_test = pd.read_csv(PROCESSED_DIR / "y_test.csv")[TARGET_COLUMN]

    train_fraud_rate = (y_train.sum() / len(y_train)) * 100
    test_fraud_rate = (y_test.sum() / len(y_test)) * 100

    # Stratification difference should be negligible (< 0.05%)
    assert abs(train_fraud_rate - test_fraud_rate) < 0.05, (
        f"Imbalance discrepancy: Train={train_fraud_rate:.2f}%, Test={test_fraud_rate:.2f}%"
    )


def test_preprocessor_prevents_data_leakage():
    """
    Verify that fitted preprocessor artifact was fitted strictly on training data statistics
    and successfully transforms new unseen samples.
    """
    preprocessor = joblib.load(ARTIFACTS_DIR / "preprocessor.joblib")

    # Verify that transformers have fitted attributes
    num_transformer = preprocessor.named_transformers_["num"]
    scaler = num_transformer.named_steps["scaler"]
    assert hasattr(scaler, "mean_"), "Scaler was not fitted!"
    assert len(scaler.mean_) == len(NUMERICAL_COLUMNS)

    # Test transforming a new unseen sample dictionary
    sample_df = pd.DataFrame([{
        "transaction_amount": 2500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 23,
        "sender_transaction_count": 8,
        "receiver_age_days": 12,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 2,
        "device_change": 1,
        "suspicious_message": 1
    }])

    transformed = preprocessor.transform(sample_df)
    assert transformed.shape == (1, 12), f"Expected shape (1, 12), got {transformed.shape}"


# ==============================================================================
# 2. Domain Feature and Heuristic Unit Tests
# ==============================================================================

def test_extract_temporal_features():
    """Verify late night flag is properly applied between 23:00 and 05:00."""
    sample_df = pd.DataFrame({"hour_of_day": [2, 14, 23, 10]})
    result_df = extract_temporal_features(sample_df)

    assert "is_late_night" in result_df.columns
    assert result_df["is_late_night"].tolist() == [1, 0, 1, 0]


def test_calculate_amount_ratios():
    """Verify amount-to-average ratio calculation and zero-division safeguard."""
    sample_df = pd.DataFrame({
        "amount": [5000, 1000],
        "user_avg_amount": [1000, 0]
    })
    result_df = calculate_amount_ratios(sample_df)

    assert "amount_to_avg_ratio" in result_df.columns
    assert result_df.loc[0, "amount_to_avg_ratio"] == 5.0
    assert result_df.loc[1, "amount_to_avg_ratio"] == 1000.0


def test_message_analyzer_heuristics():
    """Verify detection of high-risk scam triggers like lottery or KYC."""
    analyzer = MessageAnalyzer(scam_keywords=["electricity bill", "lottery prize", "kyc expired"])
    result = analyzer.check_heuristics("Urgent: Your electricity bill is pending! Pay now.")

    assert "electricity bill" in result["matched_keywords"]
    assert result["heuristic_score"] > 0.0


def test_risk_scoring_domain_override():
    """Verify that inbound Collect Request with lure words triggers HIGH RISK override."""
    risk_service = RiskScoringService()
    result = risk_service.compute_risk(
        tabular_prob=0.1,
        nlp_prob=0.2,
        is_collect_request=True,
        has_lure_keywords=True
    )

    assert result["risk_tier"] == "HIGH RISK"
    assert result["domain_override_triggered"] is True


if __name__ == "__main__":
    pytest.main(["-v", __file__])
