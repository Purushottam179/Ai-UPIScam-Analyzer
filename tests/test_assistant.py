"""
Unit and Integration Tests for AI Fraud Intelligence Assistant.
Tests context retrieval, local response engine, sensitive credential safeguards,
transaction explanations, scam threat dossiers, case summaries, empty history handling,
and external LLM fallback.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.services.context_retriever import ContextRetriever
from src.services.response_generator import AssistantResponseGenerator
from src.services.fraud_assistant import FraudAssistant
from src.services.case_database import CaseDatabase
from src.services.case_manager import FraudCaseManager


@pytest.fixture
def temp_db(tmp_path):
    """Provides an isolated SQLite database file per test."""
    db_file = tmp_path / "test_assistant_cases.db"
    return CaseDatabase(db_file)


@pytest.fixture
def retriever(temp_db):
    """Provides a ContextRetriever bound to temp_db."""
    return ContextRetriever(db=temp_db)


@pytest.fixture
def response_generator(retriever):
    """Provides an AssistantResponseGenerator instance."""
    return AssistantResponseGenerator(retriever=retriever)


@pytest.fixture
def assistant(retriever, response_generator):
    """Provides a FraudAssistant orchestrator instance."""
    return FraudAssistant(retriever=retriever, generator=response_generator)


def test_context_retriever_model_metadata(retriever):
    """Verify retriever extracts model architecture and performance metrics."""
    meta = retriever.get_model_context()

    assert "optimal_threshold" in meta
    assert meta["optimal_threshold"] == 0.30
    assert "optimal_evaluation_metrics" in meta
    assert meta["optimal_evaluation_metrics"]["accuracy"] > 0.95


def test_context_retriever_transaction_and_case(retriever, temp_db):
    """Verify retriever structures transaction and case contexts correctly."""
    txn = {
        "transaction_id": "TXN_CTX_001",
        "transaction_amount": 8500.0,
        "transaction_type": "COLLECT_REQUEST",
        "receiver_name": "Refund Desk",
        "receiver_upi_id": "refund@paytm",
        "fraud_probability": 0.885,
        "risk_category": "HIGH RISK",
        "detected_patterns": ["Suspicious Collect Request Channel Solicitation"]
    }
    t_ctx = retriever.get_transaction_context(txn)
    assert t_ctx["transaction_id"] == "TXN_CTX_001"
    assert t_ctx["amount"] == 8500.0
    assert t_ctx["fraud_prob_pct"] == "88.5%"
    assert t_ctx["risk_category"] == "HIGH RISK"

    # Register a case in temp_db and retrieve context
    mgr = FraudCaseManager(temp_db)
    c = mgr.create_case(txn, investigator="Lead Triage")
    c_ctx = retriever.get_case_context(case_id=c["case_id"])

    assert c_ctx is not None
    assert c_ctx["case_id"] == c["case_id"]
    assert c_ctx["status"] == "Open"
    assert c_ctx["assigned_investigator"] == "Lead Triage"


def test_sensitive_credential_safeguard(assistant):
    """Verify prompt detection intercepting and warning against sharing UPI PINs and OTPs."""
    dangerous_queries = [
        "Where do I enter my UPI PIN to claim my refund?",
        "Should I share my OTP with the customer care executive?",
        "What is the mpin needed to receive Rs 5000 prize?",
        "He told me to give pin on the collect request to get money."
    ]

    for dq in dangerous_queries:
        res = assistant.ask(dq)
        assert res["is_safety_warning"] is True
        assert "CRITICAL SECURITY ADVISORY" in res["response_text"]
        assert "NEVER" in res["response_text"]
        assert "receive money" in res["response_text"].lower()


def test_transaction_specific_explanation(assistant):
    """Verify assistant explains specific transaction factors when context is linked."""
    txn = {
        "transaction_id": "TXN_FLAGGED_101",
        "transaction_amount": 9200.0,
        "transaction_type": "COLLECT_REQUEST",
        "receiver_name": "Fast Loan Disbursement",
        "receiver_upi_id": "fastloan@okaxis",
        "fraud_probability": 0.915,
        "risk_category": "HIGH RISK",
        "risk_score": 91.5,
        "detected_patterns": [
            "Suspicious Collect Request Channel Solicitation",
            "High-Value Transaction Anomaly (₹9,200 > ₹3,335.20)"
        ],
        "risk_explanations": ["High-risk collect request to young beneficiary."],
        "factors_increasing_risk": [
            {"feature_name": "Inbound Collect Request", "shap_value": 0.32},
            {"feature_name": "High Amount Ratio", "shap_value": 0.24}
        ]
    }

    res = assistant.ask("Why was this transaction classified as high risk?", active_transaction=txn)

    assert "TXN_FLAGGED_101" in res["response_text"]
    assert "91.5%" in res["response_text"]
    assert "Fast Loan Disbursement" in res["response_text"]
    assert "Suspicious Collect Request Channel Solicitation" in res["response_text"]
    assert "DO NOT AUTHORIZE" in res["response_text"]


def test_transaction_safety_advisory(assistant):
    """Verify transaction safety advisory explains risk without giving absolute guarantees."""
    # High risk payment
    high_txn = {
        "transaction_id": "TXN_HIGH_55",
        "transaction_amount": 15000.0,
        "transaction_type": "COLLECT_REQUEST",
        "receiver_name": "Jackpot Winner Desk",
        "receiver_upi_id": "jackpot@upi",
        "fraud_probability": 0.94,
        "risk_category": "HIGH RISK"
    }
    res_high = assistant.ask("Is this transaction safe to proceed with?", active_transaction=high_txn)
    assert "HIGH RISK WARNING" in res_high["response_text"]
    assert "Do NOT enter your UPI PIN" in res_high["response_text"]

    # Safe payment
    safe_txn = {
        "transaction_id": "TXN_SAFE_12",
        "transaction_amount": 250.0,
        "transaction_type": "P2P",
        "receiver_name": "Sharma Chai",
        "receiver_upi_id": "sharma@oksbi",
        "fraud_probability": 0.02,
        "risk_category": "LOW RISK"
    }
    res_safe = assistant.ask("Is this transaction safe to proceed with?", active_transaction=safe_txn)
    assert "ROUTINE ACTIVITY" in res_safe["response_text"]
    assert "2.0%" in res_safe["response_text"]


def test_educational_scam_questions(assistant):
    """Verify assistant provides accurate domain threat dossiers for scam vectors."""
    # 1. Fake KYC scam
    res_kyc = assistant.ask("What are the warning signs of a fake KYC scam?")
    assert "Fake KYC" in res_kyc["response_text"]
    assert "How the Scam Works" in res_kyc["response_text"]
    assert "Red Flags" in res_kyc["response_text"]

    # 2. QR Code scam
    res_qr = assistant.ask("Why is sending money after scanning an unknown QR code risky?")
    assert "QR Code" in res_qr["response_text"]
    assert "Red Flags" in res_qr["response_text"]

    # 3. Electricity bill scam
    res_elec = assistant.ask("Explain electricity bill payment scams.")
    assert "Electricity Bill" in res_elec["response_text"]


def test_common_patterns_question(assistant):
    """Verify assistant lists empirical behavioral anomaly patterns."""
    res = assistant.ask("Which suspicious patterns are most common in my dataset?")

    assert "Most Common Fraud Patterns" in res["response_text"]
    assert "Collect Request" in res["response_text"]
    assert "Mule VPAs" in res["response_text"]
    assert "3,335.20" in res["response_text"]


def test_case_summary_question(assistant, temp_db):
    """Verify assistant summarizes investigation cases from SQLite."""
    mgr = FraudCaseManager(temp_db)
    mgr.create_case({
        "transaction_id": "TXN_CASE_TEST_1",
        "transaction_amount": 6200.0,
        "receiver_name": "Lucky Draw Org",
        "fraud_probability": 0.85,
        "risk_category": "HIGH RISK"
    }, priority="Critical")

    res = assistant.ask("Summarize my open investigation cases.")

    assert "Investigation Cases Portfolio Summary" in res["response_text"]
    assert "Total Registered Cases" in res["response_text"]
    assert "CASE-" in res["response_text"]
    assert "TXN_CASE_TEST_1" in res["response_text"]


def test_empty_dataset_and_history_handling(assistant):
    """Verify graceful handling when no transactions are in session history."""
    res = assistant.ask("Explain the latest high-risk transaction.", history_transactions=[])

    assert "No transactions have been monitored" in res["response_text"]
    assert res["engine_mode"] == "LOCAL_ENGINE"


def test_llm_fallback_and_mode_indicator(assistant):
    """Verify fallback when no external LLM is configured."""
    status = assistant.get_engine_status()

    assert "mode_label" in status
    assert "zero_cost_local_fallback" in status
    assert status["zero_cost_local_fallback"] is True

    # Test with empty query
    empty_res = assistant.ask("   ")
    assert "Please provide a question" in empty_res["response_text"]


def test_mock_external_llm_call(retriever):
    """Verify external LLM branch when configured and fallback when it fails."""
    generator = AssistantResponseGenerator(retriever=retriever)
    generator.llm_provider = "GEMINI"

    with patch.object(generator, "_call_external_llm", return_value="Mocked grounded LLM answer."):
        res = generator.generate_response("How does the fraud detection model work?")
        assert res["engine_mode"] == "LLM_GROUNDED_GEMINI"
        assert res["response_text"] == "Mocked grounded LLM answer."

    # When LLM raises an error, it seamlessly falls back to local engine
    with patch.object(generator, "_call_external_llm", side_effect=Exception("API connection timeout")):
        res_fallback = generator.generate_response("How does the fraud detection model work?")
        assert res_fallback["engine_mode"] == "LOCAL_ENGINE"
        assert "dual-signal hybrid architecture" in res_fallback["response_text"]


def test_suggested_questions_list(assistant):
    """Verify suggested questions list contains expected starter prompts."""
    suggestions = assistant.get_suggested_questions()
    assert isinstance(suggestions, list)
    assert len(suggestions) >= 5
    assert any("high risk" in s.lower() for s in suggestions)
    assert any("protect" in s.lower() for s in suggestions)

