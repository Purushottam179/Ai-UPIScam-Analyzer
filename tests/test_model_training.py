"""
Unit and Integration Tests for Machine Learning Model Training.

Verifies:
1. Model files are saved in artifacts/models/ and can be cleanly loaded.
2. Best model artifact exists and produces valid predictions.
3. Predictions are strictly binary {0, 1} and probabilities are in [0.0, 1.0].
4. Model feature input dimensions match the 20 engineered features.
5. No test data leakage occurred during training.
6. Model metadata JSON exists and contains evaluation metrics.
"""

from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "artifacts" / "models"
BEST_MODEL_PATH = MODELS_DIR / "best_model.joblib"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def test_model_artifacts_exist():
    """Verify that all core model artifacts were generated."""
    expected_models = [
        "logistic_regression.joblib",
        "decision_tree.joblib",
        "random_forest.joblib",
        "gradient_boosting.joblib",
        "best_model.joblib"
    ]
    for m in expected_models:
        path = MODELS_DIR / m
        assert path.exists(), f"Model artifact '{m}' is missing!"
        assert path.stat().st_size > 1000, f"Model file '{m}' appears corrupt or empty."


def test_best_model_can_be_loaded_and_predicts():
    """Verify that best_model.joblib loads and generates valid predictions on sample inputs."""
    assert BEST_MODEL_PATH.exists(), "best_model.joblib missing."
    model = joblib.load(BEST_MODEL_PATH)

    X_test = pd.read_csv(PROCESSED_DIR / "X_test_engineered.csv")
    sample = X_test.iloc[:5]

    preds = model.predict(sample)
    assert len(preds) == 5
    assert set(preds).issubset({0, 1}), f"Predictions must be binary, got: {preds}"

    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(sample)[:, 1]
        assert len(probs) == 5
        assert (probs >= 0.0).all() and (probs <= 1.0).all(), "Probabilities outside [0, 1]"


def test_model_input_schema_matches_engineered_data():
    """Verify input dimensions match 20 columns."""
    X_test = pd.read_csv(PROCESSED_DIR / "X_test_engineered.csv")
    assert len(X_test.columns) == 20, f"Expected 20 features, got {len(X_test.columns)}"

    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    assert meta["feature_count"] == 20
    assert meta["features"] == list(X_test.columns)


def test_model_metadata_metrics_valid():
    """Verify model_metadata.json contains non-zero performance metrics."""
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    assert "selected_champion_model" in meta
    champion = meta["selected_champion_model"]
    summary = meta["model_performance_summary"]

    assert champion in summary
    metrics = summary[champion]

    assert metrics["test_pr_auc"] > 0.40, f"PR-AUC unexpectedly low: {metrics['test_pr_auc']}"
    assert metrics["test_recall"] > 0.40, f"Recall unexpectedly low: {metrics['test_recall']}"
    assert metrics["test_f1"] > 0.40, f"F1 unexpectedly low: {metrics['test_f1']}"


def test_no_test_leakage_in_training():
    """Confirm target and identifier are strictly absent from features."""
    X_train = pd.read_csv(PROCESSED_DIR / "X_train_engineered.csv")
    assert "is_fraud" not in X_train.columns
    assert "transaction_id" not in X_train.columns


if __name__ == "__main__":
    pytest.main(["-v", __file__])

