"""
Unit and Integration Tests for Explainable Artificial Intelligence (XAI) and SHAP.

Verifies:
1. Explainer initializes successfully with champion model.
2. Global feature attributions are computed across all 20 model features.
3. Local transaction explanations generate increasing and decreasing risk factors.
4. Attribution feature names strictly match model input columns.
5. High-risk scam vectors produce positive risk-increasing attributions.
6. Fallback marginal attribution engine functions seamlessly when SHAP is disabled/mocked.
7. Fraud detector service integration returns complete XAI payload.
8. Generated diagnostic charts and audit reports exist and are non-empty.
"""

from pathlib import Path
import joblib
import pandas as pd
import pytest

from src.explainability.shap_explainer import (
    UPIExplainer,
    DEFAULT_MODEL_PATH,
    DEFAULT_TRAIN_DATA_PATH,
    FIGURES_DIR,
    REPORT_PATH
)
from src.services.fraud_detector import UPIFraudDetector

BASE_DIR = Path(__file__).resolve().parent.parent

EXPECTED_XAI_FIGURES = [
    "shap_summary_plot.png",
    "shap_bar_plot.png",
    "shap_waterfall_plot.png",
    "shap_feature_importance.png"
]


@pytest.fixture(scope="module")
def explainer_assets():
    """Load model, sample data, and initialize primary explainer."""
    model = joblib.load(DEFAULT_MODEL_PATH)
    X_train = pd.read_csv(DEFAULT_TRAIN_DATA_PATH)
    explainer = UPIExplainer(model=model, background_data=X_train, feature_names=list(X_train.columns))
    return model, X_train, explainer


def test_explainer_initialization(explainer_assets):
    """Verify explainer initializes with valid engine type and base value."""
    _, X_train, explainer = explainer_assets
    assert explainer.engine_type in ["TreeSHAP", "MarginalAttributionFallback"]
    assert len(explainer.feature_names) == 20
    assert list(explainer.feature_names) == list(X_train.columns)


def test_global_explanations_generated(explainer_assets):
    """Verify global feature ranking contains all 20 features and valid statistics."""
    _, X_train, explainer = explainer_assets
    global_df, shap_obj = explainer.explain_global(X_train, sample_size=100)

    assert len(global_df) == 20
    assert "Feature" in global_df.columns
    assert "Mean_Abs_SHAP" in global_df.columns
    assert "Importance_Pct" in global_df.columns
    assert (global_df["Mean_Abs_SHAP"] >= 0.0).all()
    assert abs(global_df["Importance_Pct"].sum() - 100.0) < 0.5


def test_local_explanation_structure(explainer_assets):
    """Verify explain_local returns structured dictionaries with factors and attributions."""
    _, X_train, explainer = explainer_assets
    sample_row = X_train.iloc[[0]]
    local_res = explainer.explain_local(sample_row)

    assert "engine_used" in local_res
    assert "base_value" in local_res
    assert "feature_attributions" in local_res
    assert "factors_increasing_risk" in local_res
    assert "factors_decreasing_risk" in local_res

    assert len(local_res["feature_attributions"]) == 20
    assert isinstance(local_res["factors_increasing_risk"], list)
    assert isinstance(local_res["factors_decreasing_risk"], list)


def test_local_explanation_directionality(explainer_assets):
    """Verify that a high-risk collect scam transaction produces positive attribution on collect request."""
    _, _, explainer = explainer_assets
    scam_row = pd.DataFrame([{
        "transaction_amount": 15000.0, "transaction_hour": 23, "sender_transaction_count": 8,
        "receiver_age_days": 5, "is_new_receiver": 1, "location_mismatch": 1,
        "failed_attempts": 2, "device_change": 1, "suspicious_message": 1,
        "high_amount_flag": 1, "night_transaction": 1, "receiver_risk": 1,
        "transaction_frequency_risk": 0, "failed_attempt_risk": 1, "device_location_risk": 1,
        "new_receiver_high_amount": 1, "suspicious_activity_score": 7,
        "transaction_type_COLLECT_REQUEST": 1, "transaction_type_P2M": 0, "transaction_type_P2P": 0
    }])

    local_res = explainer.explain_local(scam_row)
    attribs = local_res["feature_attributions"]

    # Collect request and suspicious message should have positive SHAP impact
    assert attribs["transaction_type_COLLECT_REQUEST"] > 0
    assert len(local_res["factors_increasing_risk"]) > 0


def test_fallback_engine_when_forced(explainer_assets):
    """Verify fallback marginal attribution engine works without requiring SHAP."""
    model, X_train, _ = explainer_assets
    fallback_explainer = UPIExplainer(
        model=model, background_data=X_train, feature_names=list(X_train.columns), force_fallback=True
    )
    assert fallback_explainer.engine_type == "MarginalAttributionFallback"

    sample_row = X_train.iloc[[0]]
    fallback_res = fallback_explainer.explain_local(sample_row)

    assert fallback_res["engine_used"] == "MarginalAttributionFallback"
    assert len(fallback_res["feature_attributions"]) == 20
    assert len(fallback_res["factors_increasing_risk"]) + len(fallback_res["factors_decreasing_risk"]) > 0


def test_fraud_detector_service_xai_integration():
    """Verify that UPIFraudDetector returns XAI explanations and SHAP attributions."""
    detector = UPIFraudDetector()

    valid_txn = {
        "transaction_amount": 12000.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 22,
        "sender_transaction_count": 5,
        "receiver_age_days": 10,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 1,
        "device_change": 0,
        "suspicious_message": 1
    }

    result = detector.predict_transaction(valid_txn)

    assert "factors_increasing_risk" in result
    assert "factors_decreasing_risk" in result
    assert "shap_attribution" in result
    assert "explainer_engine" in result
    assert len(result["shap_attribution"]) == 20
    assert len(result["factors_increasing_risk"]) > 0


def test_xai_figures_exist_and_non_empty():
    """Verify all 4 SHAP visual diagnostic PNG files are generated and non-empty."""
    for fig_name in EXPECTED_XAI_FIGURES:
        p = FIGURES_DIR / fig_name
        assert p.exists(), f"XAI figure missing: {fig_name}"
        assert p.stat().st_size > 5000, f"XAI figure corrupt or empty: {fig_name}"


def test_xai_report_exists_and_valid():
    """Verify reports/xai_report.txt contains required sections."""
    assert REPORT_PATH.exists(), "xai_report.txt missing!"
    content = REPORT_PATH.read_text(encoding="utf-8")

    assert "EXPLAINABLE ARTIFICIAL INTELLIGENCE (XAI) SHAP AUDIT REPORT" in content
    assert "WHY SHAP (SHAPLEY ADDITIVE EXPLANATIONS) IS EMPLOYED" in content
    assert "GLOBAL FEATURE INFLUENCE RANKING" in content
    assert "LOCAL EXPLANATION CASE STUDIES" in content


if __name__ == "__main__":
    pytest.main(["-v", __file__])

