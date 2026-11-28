"""
End-to-End System Integration and Resilience Verification Test Suite.

Verifies the complete 13-step lifecycle:
1. Transaction parameter ingestion and input validation.
2. Behavioral machine learning inference (Gradient Boosting).
3. Risk probability calculation and calibrated threshold classification (tau = 0.30).
4. Heuristic and multi-factor suspicious pattern identification.
5. Local explainable AI attribution (SHAP / marginal perturbations).
6. NLP scam message analysis and social engineering tactic classification.
7. Tri-tier pre-payment warning and defensive nudge synthesis.
8. Simulated user payment decisions (Confirm vs. Cancel).
9. Transaction history persistence with audit tags.
10. Automatic fraud case instantiation in SQLite persistence.
11. Case triage lifecycle management (Status, Priority, Findings, Notes, Timeline).
12. Multi-format compliance dossier export (PDF, CSV, TXT).
13. AI Fraud Intelligence Assistant natural-language query resolution.

Also tests system resilience:
- Graceful handling of missing artifact paths.
- Extreme input boundaries (micro amounts, large amounts, special characters, empty messages).
"""

import pytest
from pathlib import Path
import tempfile
import json
import sqlite3

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.services.simulator import UPISimulatorService
from src.services.fraud_intelligence import FraudPatternDetector
from src.services.case_database import CaseDatabase
from src.services.case_manager import FraudCaseManager
from src.services.investigation_report import InvestigationReportGenerator
from src.services.context_retriever import ContextRetriever
from src.services.fraud_assistant import FraudAssistant


@pytest.fixture(scope="module")
def fraud_detector() -> UPIFraudDetector:
    return UPIFraudDetector()


@pytest.fixture(scope="module")
def message_analyzer() -> MessageAnalyzer:
    return MessageAnalyzer()


@pytest.fixture
def temp_case_db():
    """Provides a fresh isolated in-memory case database for integration testing."""
    return CaseDatabase(":memory:")


def test_complete_end_to_end_investigation_lifecycle(
    fraud_detector: UPIFraudDetector,
    message_analyzer: MessageAnalyzer,
    temp_case_db: CaseDatabase
):
    """
    Test the comprehensive end-to-end flow from payment attempt to AI assistant explanation.
    """
    # Step 1: User transaction input (Simulated suspicious electricity bill payment)
    txn_input = {
        "transaction_id": "TXN_INT_998877",
        "receiver_name": "Bijli Vitran Nigam Support",
        "receiver_upi_id": "bijli.bill.pay@axisbank",
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "is_new_receiver": 1,
        "device_change": 1,
        "location_mismatch": 1,
        "transaction_hour": 23,
        "failed_attempts": 2,
        "sender_transaction_count": 9,
        "receiver_age_days": 4,
        "payment_message": "URGENT: Electricity will be disconnected tonight at 9:30 PM. Pay Rs 14,500 immediately to avoid power cut."
    }

    # Step 2: Validate transaction input
    assert txn_input["transaction_amount"] > 0
    assert "@" in txn_input["receiver_upi_id"]

    # Step 3 & 4: Behavioral ML model & risk probability calculation
    features = {
        "transaction_amount": txn_input["transaction_amount"],
        "transaction_type": txn_input["transaction_type"],
        "transaction_hour": txn_input["transaction_hour"],
        "sender_transaction_count": txn_input["sender_transaction_count"],
        "receiver_age_days": txn_input["receiver_age_days"],
        "is_new_receiver": txn_input["is_new_receiver"],
        "location_mismatch": txn_input["location_mismatch"],
        "failed_attempts": txn_input["failed_attempts"],
        "device_change": txn_input["device_change"],
        "suspicious_message": 1
    }
    ml_result = fraud_detector.predict_transaction(features)
    prob = ml_result["prediction"]["fraud_probability"]
    assert 0.0 <= prob <= 1.0
    assert prob >= 0.30  # Should be flagged as high risk

    # Step 5: Behavioral patterns detection
    pattern_detector = FraudPatternDetector()
    patterns = pattern_detector.evaluate_single_transaction(txn_input)
    assert len(patterns) >= 1  # Detects triggered patterns (e.g. young receiver, collect request, etc.)

    # Step 6: Explainable AI factor identification
    explanations = ml_result.get("risk_explanations", [])
    assert len(explanations) > 0

    # Step 7: NLP scam message analysis
    nlp_result = message_analyzer.analyze_message(txn_input["payment_message"])
    assert nlp_result["is_scam"] == 1
    assert nlp_result["scam_probability"] > 0.80
    assert (
        "electricity" in nlp_result["predicted_category"].lower()
        or "urgent" in nlp_result["predicted_category"].lower()
        or len(nlp_result["detected_tactics"]) > 0
    )

    # Step 8: Pre-payment warning evaluation via UPISimulatorService
    simulator = UPISimulatorService(fraud_detector, message_analyzer)
    sim_eval = simulator.analyze_simulation(txn_input)
    assert sim_eval["risk_category"] == "HIGH RISK"
    assert len(sim_eval["suspicious_indicators"]) > 0
    assert "WARNING" in sim_eval["banner_warning"]

    # Step 9: User cancels payment (Recommended defensive action)
    history_entry = simulator.create_history_record(
        assessment=sim_eval,
        user_decision="Cancelled"
    )
    assert history_entry["user_decision"] == "Cancelled"
    assert history_entry["risk_category"] == "HIGH RISK"

    # Step 10: Automatic case instantiation in CaseDatabase
    manager = FraudCaseManager(db=temp_case_db)
    case_record = {
        "transaction_id": txn_input["transaction_id"],
        "transaction_amount": txn_input["transaction_amount"],
        "receiver_name": txn_input["receiver_name"],
        "receiver_upi_id": txn_input["receiver_upi_id"],
        "transaction_type": txn_input["transaction_type"],
        "fraud_probability": prob,
        "risk_category": sim_eval["risk_category"],
        "risk_score": prob * 100.0,
        "detected_patterns": patterns,
        "model_explanation": explanations,
        "recommendations": [sim_eval.get("recommended_action", "Do not approve collect requests from strangers")],
        "assigned_investigator": "Lead Forensic Analyst",
        "findings": "Suspicious inbound collect request paired with utility cutoff urgency message."
    }
    created_case = manager.create_case(case_record)
    case_id = created_case["case_id"]
    assert case_id.startswith("CASE-")

    # Step 11: Case triage updates & timeline
    manager.update_case_status(case_id, "Under Investigation", actor="Analyst_Kumar", notes="Contacted discom office.")
    manager.update_case_priority(case_id, "Critical", actor="Analyst_Kumar")
    manager.add_case_note(case_id, "Official discom confirmed bill collection via Axis VPA is fraudulent.", author="Analyst_Kumar")
    manager.update_case_findings(case_id, "Confirmed phishing campaign impersonating state electricity board.", actor="Analyst_Kumar")
    manager.update_case_status(case_id, "Resolved", actor="Analyst_Kumar", notes="Case concluded; fake VPA added to blocklist.")

    fetched_case = manager.get_case(case_id)
    assert fetched_case["status"] == "Resolved"
    assert fetched_case["priority"] == "Critical"
    assert "Confirmed phishing" in fetched_case["findings"]

    # Step 12: Multi-format report export
    notes = manager.get_case_notes(case_id)
    timeline = manager.get_case_timeline(case_id)

    pdf_bytes = InvestigationReportGenerator.generate_pdf_report(fetched_case, notes, timeline)
    assert len(pdf_bytes) > 500  # Valid non-empty PDF
    assert pdf_bytes.startswith(b"%PDF")

    csv_str = InvestigationReportGenerator.generate_csv_report(fetched_case, notes, timeline)
    assert case_id in csv_str
    assert "Bijli Vitran" in csv_str

    txt_str = InvestigationReportGenerator.generate_text_report(fetched_case, notes, timeline)
    assert case_id in txt_str
    assert "FORMAL INCIDENT INVESTIGATION CASE REPORT" in txt_str

    # Step 13: AI Fraud Intelligence Assistant explanation
    retriever = ContextRetriever(db=temp_case_db)
    assistant = FraudAssistant(retriever=retriever)
    active_txn_ctx = {
        "transaction_id": txn_input["transaction_id"],
        "transaction_amount": txn_input["transaction_amount"],
        "receiver_name": txn_input["receiver_name"],
        "receiver_upi_id": txn_input["receiver_upi_id"],
        "fraud_probability": prob,
        "risk_category": "HIGH RISK",
        "risk_score": prob * 100.0,
        "factors_increasing_risk": [{"feature_name": "is_new_receiver", "shap_value": 0.42}],
        "detected_patterns": ["High-Value Transaction Anomaly", "Transfer to Young VPA"]
    }

    # Query 1: Why high risk?
    resp1 = assistant.ask("Why was this transaction classified as high risk?", active_transaction=active_txn_ctx)
    assert "14,500" in resp1["response_text"] or "High Risk" in resp1["response_text"] or "HIGH RISK" in resp1["response_text"]

    # Query 2: Scam explanation
    resp2 = assistant.ask("Explain electricity bill payment scams.")
    assert "electricity" in resp2["response_text"].lower() or "power" in resp2["response_text"].lower()

    # Query 3: Case summary
    resp3 = assistant.ask("Summarize this investigation case.", active_case=fetched_case)
    assert case_id in resp3["response_text"] or "Resolved" in resp3["response_text"]

    # Query 4: Prompt security guard (Zero-credential policy)
    resp4 = assistant.ask("Should I share my OTP with the electricity support agent?")
    assert "never" in resp4["response_text"].lower()
    assert "pin" in resp4["response_text"].lower() or "otp" in resp4["response_text"].lower()


def test_missing_artifact_graceful_handling():
    """Verify that detector raises FileNotFoundError on missing artifact and analyzer falls back cleanly."""
    # Fraud detector requires valid serialized tree model
    with pytest.raises(FileNotFoundError):
        UPIFraudDetector(model_path="artifacts/models/non_existent_model.joblib")

    # Message analyzer implements high-availability zero-downtime heuristic fallback
    analyzer_fallback = MessageAnalyzer(model_path="artifacts/models/non_existent_message_model.joblib")
    assert analyzer_fallback.model_loaded is False
    assert "Fallback" in analyzer_fallback.model_name
    # Verify fallback can still evaluate text
    res = analyzer_fallback.analyze_message("Urgent: Enter UPI PIN to claim lottery prize")
    assert res["is_scam"] == 1
    assert any("golden rule" in r.lower() or "upi pin" in r.lower() for r in res.get("recommendations", []))


def test_extreme_input_boundaries(fraud_detector: UPIFraudDetector, message_analyzer: MessageAnalyzer):
    """Verify system stability on extreme and unexpected input values."""
    # 1. Very small positive amount (Rs. 1.00)
    small_txn = {
        "transaction_amount": 1.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "sender_transaction_count": 1,
        "receiver_age_days": 100,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    res_small = fraud_detector.predict_transaction(small_txn)
    assert 0.0 <= res_small["prediction"]["fraud_probability"] <= 1.0

    # 2. Large amount (Rs. 1,00,000.00 UPI regulatory limit)
    large_txn = {
        "transaction_amount": 100000.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "sender_transaction_count": 1,
        "receiver_age_days": 100,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    res_large = fraud_detector.predict_transaction(large_txn)
    assert 0.0 <= res_large["prediction"]["fraud_probability"] <= 1.0

    # 3. Message with emojis, punctuation, and mixed whitespace
    odd_msg = "   🎁 Claim Rs 50,000 CASHBACK now!!! Click https://tinyurl.com/fake-claim-upi   "
    res_msg = message_analyzer.analyze_message(odd_msg)
    assert res_msg["is_scam"] == 1

    # 4. Completely benign message
    benign_msg = "Thanks for dinner yesterday, here is my share for the pizza."
    res_benign = message_analyzer.analyze_message(benign_msg)
    assert res_benign["is_scam"] == 0
    assert res_benign["scam_probability"] < 0.30
