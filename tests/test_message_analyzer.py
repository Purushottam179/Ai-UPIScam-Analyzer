"""
Unit and Integration Tests for NLP Scam Message and Social Engineering Detection.

Verifies:
1. Text normalization and phishing token preservation.
2. Model artifact loading from message_model.joblib.
3. Accurate classification of scam vectors (KYC, electricity, lottery, PIN theft, remote access).
4. Proper handling of legitimate messages and normal transaction notes.
5. Critical domain override on PIN-to-receive and screen-sharing lures.
6. Boundary conditions (empty strings, None, malformed input).
7. Backward compatibility of output dictionary structure.
8. Graceful fallback when model artifact is unavailable.
"""

import pytest
from pathlib import Path
from src.services.message_analyzer import (
    MessageAnalyzer,
    clean_and_normalize_text,
    DEFAULT_MODEL_PATH
)


@pytest.fixture
def analyzer():
    """Fixture providing initialized MessageAnalyzer with trained model."""
    return MessageAnalyzer(auto_load=True)


@pytest.fixture
def heuristic_analyzer():
    """Fixture providing fallback MessageAnalyzer with heuristics only."""
    return MessageAnalyzer(auto_load=False)


def test_text_normalization():
    """Verify URL, phone number, and rupee amounts are replaced with tokens."""
    raw = "Click http://scam-bank.xyz or call 9876543210 to claim Rs. 50,000 immediately!"
    cleaned = clean_and_normalize_text(raw)

    assert "<url>" in cleaned or "<URL>" in cleaned.upper()
    assert "<phone>" in cleaned or "<PHONE>" in cleaned.upper()
    assert "<amount>" in cleaned or "<AMOUNT>" in cleaned.upper()
    assert "immediately" in cleaned


def test_model_loading_and_attributes(analyzer):
    """Verify default trained model bundle loads properly."""
    assert DEFAULT_MODEL_PATH.exists(), "Trained message model artifact missing"
    assert analyzer.model_loaded is True
    assert analyzer.model is not None
    assert analyzer.vectorizer is not None


def test_legitimate_bank_message(analyzer):
    """Verify standard legitimate banking SMS alerts are classified as SAFE."""
    msg = "Dear Customer, your account XX9876 has been debited by Rs. 450.00 on 16-11-2026. Ref UPI/23456789. If not done by you, contact bank."
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "SAFE"
    assert res["scam_probability"] < 0.30
    assert res["is_scam"] is False
    assert "Legitimate" in res["predicted_category"]


def test_legitimate_merchant_note(analyzer):
    """Verify standard payment remarks are classified as SAFE."""
    msg = "Payment for dinner and cold drinks with friends"
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "SAFE"
    assert res["scam_probability"] < 0.30


def test_fake_kyc_suspension_detection(analyzer):
    """Verify fake KYC expiration and account freeze lures are flagged as HIGH RISK."""
    msg = "Your SBI bank account is blocked due to incomplete KYC! Update PAN and Aadhaar immediately at http://sbi-kyc-verify.net"
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] in ["HIGH RISK", "SUSPICIOUS"]
    assert res["scam_probability"] >= 0.70
    assert res["is_scam"] is True
    assert any("KYC" in reason or "freeze" in reason or "hyperlink" in reason for reason in res["reasons"])


def test_electricity_bill_scam_detection(analyzer):
    """Verify fake electricity disconnection alerts are flagged as scams."""
    msg = "Dear consumer your electricity power will be disconnected at 9:30 PM due to pending bill. Call helpline officer 9812345678 immediately."
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "HIGH RISK"
    assert res["scam_probability"] >= 0.70
    assert "Electricity Bill Disconnection Scam" in res["detected_tactics"]


def test_lottery_and_reward_scam(analyzer):
    """Verify lottery and lucky draw lures are detected."""
    msg = "Congratulations! You have won Rs 25,00,000 in KBC Lucky Draw. Claim your prize money now at http://kbc-reward.com"
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "HIGH RISK"
    assert res["scam_probability"] >= 0.70
    assert "Lottery & Prize Lures" in res["detected_tactics"]


def test_critical_pin_to_receive_override(analyzer):
    """Verify critical UPI rule: Entering PIN to receive money triggers immediate domain override."""
    msg = "Please enter your 6-digit UPI PIN to receive cashback refund of Rs. 1,000 directly into your bank account."
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "HIGH RISK"
    assert res["scam_probability"] >= 0.95
    assert res["domain_override_triggered"] is True
    assert any("GOLDEN RULE" in rec for rec in res["recommendations"])


def test_remote_access_trojan_detection(analyzer):
    """Verify mentions of remote control tools (AnyDesk, TeamViewer) trigger critical alert."""
    msg = "Kindly install AnyDesk app from play store for remote verification of your failed transaction refund."
    res = analyzer.analyze_message(msg)

    assert res["risk_tier"] == "HIGH RISK"
    assert res["scam_probability"] >= 0.90
    assert res["domain_override_triggered"] is True
    assert "Remote Access & Screen Sharing Trojan" in res["detected_tactics"]


def test_empty_and_null_input_handling(analyzer):
    """Verify empty string, whitespace, and None do not raise errors."""
    for val in ["", "   ", None]:
        res = analyzer.analyze_message(val)
        assert res["risk_tier"] == "SAFE"
        assert res["scam_probability"] == 0.0
        assert res["is_scam"] is False


def test_output_dictionary_completeness(analyzer):
    """Verify all expected keys and types exist in analyzer response."""
    msg = "Dear user, electricity bill Rs. 850 is due. Pay on portal."
    res = analyzer.analyze_message(msg)

    expected_keys = [
        "text", "cleaned_text", "matched_keywords", "heuristic_score",
        "ml_text_score", "final_text_risk_score", "scam_probability",
        "risk_level", "risk_tier", "is_scam", "predicted_category",
        "detected_tactics", "domain_override_triggered", "reasons",
        "recommendations", "engine_used", "disclaimer"
    ]
    for key in expected_keys:
        assert key in res, f"Expected key '{key}' missing from output"

    assert 0.0 <= res["scam_probability"] <= 1.0
    assert isinstance(res["reasons"], list) and len(res["reasons"]) > 0
    assert isinstance(res["recommendations"], list) and len(res["recommendations"]) > 0


def test_backward_compatibility_heuristics(heuristic_analyzer):
    """Verify check_heuristics method maintains backward compatibility."""
    res = heuristic_analyzer.check_heuristics("Urgent: Your electricity bill is pending! Pay now.")
    assert "electricity bill" in res["matched_keywords"]
    assert res["heuristic_score"] > 0.0


def test_fallback_when_model_absent(tmp_path):
    """Verify analyzer operates using heuristic engine when model file is missing."""
    dummy_path = tmp_path / "non_existent_model.joblib"
    fallback_analyzer = MessageAnalyzer(model_path=dummy_path, auto_load=True)

    assert fallback_analyzer.model_loaded is False
    res = fallback_analyzer.analyze_message("Electricity bill pending, power cut soon.")
    assert res["risk_tier"] in ["SUSPICIOUS", "HIGH RISK"]
    assert res["heuristic_score"] > 0.0

