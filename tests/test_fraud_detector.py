"""
Unit and Integration Tests for UPI Fraud Detection Engine and Risk Scoring System.

Verifies:
1. Engine and fitted artifacts load cleanly.
2. Valid transactions produce mathematically consistent probabilities [0.0, 1.0].
3. Invalid amounts (<= 0) raise informative ValueErrors.
4. Missing required fields raise ValueErrors.
5. Unsupported transaction types are rejected.
6. Optimal decision threshold (0.30) governs binary class label assignment.
7. Three-tier risk scoring (LOW, MEDIUM, HIGH) behaves deterministically.
8. Explanations only fire for indicators genuinely active in the transaction.
9. Domain override rule elevates Collect Requests with scam messages to HIGH RISK.
10. System includes clear non-blocking advisory disclaimers.
"""

import pytest
from src.services.fraud_detector import UPIFraudDetector
from src.services.risk_scoring import RiskScoringService


@pytest.fixture(scope="module")
def detector() -> UPIFraudDetector:
    """Fixture providing initialized fraud detector instance."""
    return UPIFraudDetector()


def test_engine_initialization(detector: UPIFraudDetector):
    """Verify that model, metadata, and transformer load without error."""
    assert detector.model is not None, "Model failed to load."
    assert detector.feature_engineer is not None, "Feature engineer failed to load."
    assert detector.classification_threshold == 0.30, f"Expected threshold 0.30, got {detector.classification_threshold}"
    assert len(detector.expected_features) == 20, f"Expected 20 features, got {len(detector.expected_features)}"


def test_valid_transaction_prediction(detector: UPIFraudDetector):
    """Verify end-to-end evaluation on a valid transaction."""
    valid_txn = {
        "transaction_amount": 500.0,
        "transaction_type": "P2M",
        "transaction_hour": 15,
        "sender_transaction_count": 4,
        "receiver_age_days": 300,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }

    result = detector.predict_transaction(valid_txn)

    assert "prediction" in result
    assert "risk_assessment" in result
    assert "risk_explanations" in result
    assert "system_disclaimer" in result

    pred = result["prediction"]
    assert 0.0 <= pred["fraud_probability"] <= 1.0
    assert 0.0 <= pred["legitimate_probability"] <= 1.0
    assert abs((pred["fraud_probability"] + pred["legitimate_probability"]) - 1.0) < 1e-3
    assert pred["predicted_label"] in ["LEGITIMATE", "FRAUD"]

    risk = result["risk_assessment"]
    assert risk["risk_category"] in ["LOW RISK", "MEDIUM RISK", "HIGH RISK"]
    assert 0.0 <= risk["risk_score"] <= 100.0


def test_invalid_amount_rejection(detector: UPIFraudDetector):
    """Verify that non-positive transaction amounts raise ValueError."""
    bad_txns = [
        {"transaction_amount": 0.0, "transaction_type": "P2P", "transaction_hour": 12, "sender_transaction_count": 1, "receiver_age_days": 10, "is_new_receiver": 0, "location_mismatch": 0, "failed_attempts": 0, "device_change": 0, "suspicious_message": 0},
        {"transaction_amount": -150.0, "transaction_type": "P2P", "transaction_hour": 12, "sender_transaction_count": 1, "receiver_age_days": 10, "is_new_receiver": 0, "location_mismatch": 0, "failed_attempts": 0, "device_change": 0, "suspicious_message": 0}
    ]

    for bad in bad_txns:
        with pytest.raises(ValueError, match="amount must be strictly positive"):
            detector.predict_transaction(bad)


def test_missing_required_fields_rejection(detector: UPIFraudDetector):
    """Verify that omitting required fields raises ValueError."""
    incomplete_txn = {
        "transaction_amount": 1000.0,
        "transaction_type": "P2P"
        # Missing other 8 fields
    }

    with pytest.raises(ValueError, match="Missing required transaction field"):
        detector.predict_transaction(incomplete_txn)


def test_unsupported_transaction_type_rejection(detector: UPIFraudDetector):
    """Verify that invalid payment rails raise ValueError."""
    invalid_rail_txn = {
        "transaction_amount": 500.0,
        "transaction_type": "CRYPTO_PULL",  # Unsupported
        "transaction_hour": 12,
        "sender_transaction_count": 1,
        "receiver_age_days": 10,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }

    with pytest.raises(ValueError, match="Unsupported transaction_type"):
        detector.predict_transaction(invalid_rail_txn)


def test_risk_classification_categories():
    """Verify RiskScoringService maps probabilities to LOW, MEDIUM, and HIGH risk accurately."""
    risk_service = RiskScoringService(medium_risk_threshold=0.30, high_risk_threshold=0.70)

    # Below 0.30 -> LOW RISK
    low_res = risk_service.calculate_risk(0.12)
    assert low_res["risk_category"] == "LOW RISK"
    assert low_res["color_badge"] == "green"

    # Between 0.30 and 0.70 -> MEDIUM RISK
    med_res = risk_service.calculate_risk(0.45)
    assert med_res["risk_category"] == "MEDIUM RISK"
    assert med_res["color_badge"] == "yellow"

    # 0.70 and above -> HIGH RISK
    high_res = risk_service.calculate_risk(0.85)
    assert high_res["risk_category"] == "HIGH RISK"
    assert high_res["color_badge"] == "red"


def test_domain_override_for_collect_with_message():
    """Verify inbound Collect Request with suspicious note triggers HIGH RISK override."""
    risk_service = RiskScoringService(medium_risk_threshold=0.30, high_risk_threshold=0.70)

    # Low raw probability (0.15) but collect + suspicious message active
    override_res = risk_service.calculate_risk(
        fraud_probability=0.15,
        is_collect_request=True,
        has_suspicious_message=True
    )

    assert override_res["risk_category"] == "HIGH RISK"
    assert override_res["domain_override_applied"] is True
    assert override_res["risk_score"] >= 95.0


def test_risk_explanations_only_for_present_indicators(detector: UPIFraudDetector):
    """Verify explanations describe only active risk indicators."""
    # 1. Clean transaction
    clean_txn = {
        "transaction_amount": 200.0,
        "transaction_type": "P2M",
        "transaction_hour": 14,
        "sender_transaction_count": 2,
        "receiver_age_days": 500,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    res_clean = detector.predict_transaction(clean_txn)
    assert "No anomalous risk indicators identified" in res_clean["risk_explanations"][0]

    # 2. Late night transaction with new receiver
    night_txn = {
        "transaction_amount": 500.0,
        "transaction_type": "P2P",
        "transaction_hour": 3,  # 3 AM
        "sender_transaction_count": 2,
        "receiver_age_days": 500,
        "is_new_receiver": 1,  # New receiver
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    res_night = detector.predict_transaction(night_txn)
    explanations_text = " ".join(res_night["risk_explanations"])
    assert "off-peak hours" in explanations_text
    assert "First-time transfer" in explanations_text
    assert "Device alteration" not in explanations_text  # Device change was 0


def test_hypothetical_scam_prediction(detector: UPIFraudDetector):
    """Verify obvious scam scenario generates HIGH RISK and appropriate advisory."""
    scam_txn = {
        "transaction_amount": 25000.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 22,
        "sender_transaction_count": 10,
        "receiver_age_days": 5,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 2,
        "device_change": 1,
        "suspicious_message": 1
    }
    result = detector.predict_transaction(scam_txn)

    assert result["prediction"]["predicted_label"] == "FRAUD"
    assert result["risk_assessment"]["risk_category"] == "HIGH RISK"
    assert result["prediction"]["fraud_probability"] > 0.70
    assert "CRITICAL ADVISORY" in result["risk_assessment"]["recommended_action"]


if __name__ == "__main__":
    pytest.main(["-v", __file__])

