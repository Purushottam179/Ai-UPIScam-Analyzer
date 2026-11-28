"""
Edge Case and Boundary Value Test Suite for AI-Powered UPI Fraud Detection System.

Verifies system resilience against:
1. Zero transaction amount.
2. Negative transaction amount.
3. Extremely large transaction amount.
4. Empty receiver information.
5. Invalid UPI ID format.
6. Missing timestamps.
7. Empty messages.
8. Very long messages.
9. Missing datasets handling.
10. Missing model artifacts handling.
11. Corrupted model files handling.
12. Empty transaction history handling.
13. Empty investigation database handling.
14. Invalid CSV files handling.
15. Database connection failures and error handling.
"""

import pytest
import os
import tempfile
import json
from pathlib import Path
import pandas as pd
import sqlite3

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer, clean_and_normalize_text
from src.services.case_database import CaseDatabase
from src.services.case_manager import FraudCaseManager
from src.services.fraud_intelligence import FraudPatternDetector
from src.services.context_retriever import ContextRetriever
from src.services.response_generator import AssistantResponseGenerator
from src.services.monitoring_engine import FraudMonitoringEngine
from src.services.investigation_report import InvestigationReportGenerator
from src.data.load_data import load_raw_transactions, validate_dataset_schema


@pytest.fixture(scope="module")
def detector():
    return UPIFraudDetector()


@pytest.fixture(scope="module")
def message_analyzer():
    return MessageAnalyzer()


# ==============================================================================
# 1. Zero & Negative Transaction Amounts
# ==============================================================================

def test_zero_transaction_amount(detector):
    """Verify zero transaction amount is rejected gracefully with ValueError."""
    raw_txn = {
        "transaction_amount": 0.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "sender_transaction_count": 3,
        "receiver_age_days": 100,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    with pytest.raises(ValueError, match="strictly positive"):
        detector.validate_transaction_input(raw_txn)


def test_negative_transaction_amount(detector):
    """Verify negative transaction amount is rejected gracefully with ValueError."""
    raw_txn = {
        "transaction_amount": -1500.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "sender_transaction_count": 3,
        "receiver_age_days": 100,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    with pytest.raises(ValueError, match="strictly positive"):
        detector.validate_transaction_input(raw_txn)


# ==============================================================================
# 2. Extremely Large Transaction Amount
# ==============================================================================

def test_extremely_large_transaction_amount(detector):
    """Verify system handles ultra-high transaction amounts (e.g. 100 Crore) without crash."""
    raw_txn = {
        "transaction_amount": 1_000_000_000.0,  # 1 Billion INR
        "transaction_type": "P2P",
        "transaction_hour": 15,
        "sender_transaction_count": 5,
        "receiver_age_days": 180,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }
    validated = detector.validate_transaction_input(raw_txn)
    assert validated["transaction_amount"] == 1_000_000_000.0

    result = detector.predict_transaction(raw_txn)
    assert "prediction" in result
    assert "fraud_probability" in result["prediction"]
    assert 0.0 <= result["prediction"]["fraud_probability"] <= 1.0


# ==============================================================================
# 3. Empty Receiver Information & Invalid UPI ID Format
# ==============================================================================

def test_empty_receiver_information():
    """Verify CaseManager rejects empty receiver name or empty VPA."""
    db = CaseDatabase(":memory:")
    manager = FraudCaseManager(db)

    # Empty receiver name
    with pytest.raises(ValueError, match="Receiver name cannot be empty"):
        manager.create_case_from_transaction(
            transaction_id="TXN_EDGE_001",
            amount=500.0,
            transaction_type="P2P",
            receiver_name="",
            receiver_upi_id="valid@upi",
            fraud_probability=0.85,
            risk_category="HIGH RISK",
            risk_score=85.0
        )

    # Empty receiver UPI ID
    with pytest.raises(ValueError, match="Receiver UPI ID cannot be empty"):
        manager.create_case_from_transaction(
            transaction_id="TXN_EDGE_002",
            amount=500.0,
            transaction_type="P2P",
            receiver_name="John Doe",
            receiver_upi_id="",
            fraud_probability=0.85,
            risk_category="HIGH RISK",
            risk_score=85.0
        )


def test_invalid_upi_id_format():
    """Verify CaseManager rejects invalid VPA format (missing @)."""
    db = CaseDatabase(":memory:")
    manager = FraudCaseManager(db)

    with pytest.raises(ValueError, match="Invalid UPI ID format"):
        manager.create_case_from_transaction(
            transaction_id="TXN_EDGE_003",
            amount=500.0,
            transaction_type="P2P",
            receiver_name="Jane Doe",
            receiver_upi_id="invalid_vpa_without_at_symbol",
            fraud_probability=0.85,
            risk_category="HIGH RISK",
            risk_score=85.0
        )


# ==============================================================================
# 4. Missing Timestamps
# ==============================================================================

def test_missing_timestamps_default_behavior():
    """Verify CaseDatabase auto-populates created_at and updated_at when missing."""
    db = CaseDatabase(":memory:")
    case_record = {
        "case_id": "CASE-TIME-01",
        "transaction_id": "TXN-TIME-01",
        "transaction_amount": 1000.0,
        "receiver_name": "Test Payee",
        "receiver_upi_id": "payee@upi",
        "transaction_type": "P2P",
        "fraud_probability": 0.50,
        "risk_category": "SUSPICIOUS",
        "risk_score": 50.0
    }
    # No created_at or updated_at provided
    cid = db.insert_case(case_record)
    retrieved = db.get_case(cid)
    assert retrieved is not None
    assert retrieved["created_at"] is not None
    assert len(retrieved["created_at"]) > 0


# ==============================================================================
# 5. Empty & Very Long Messages
# ==============================================================================

def test_empty_message_handling(message_analyzer):
    """Verify empty string, whitespace string, or None returns safe baseline without crashing."""
    for empty_val in ["", "   ", "\n\t", None]:
        res = message_analyzer.analyze_message(empty_val)
        assert res["risk_tier"] == "SAFE"
        assert res["scam_probability"] == 0.0
        assert res["is_scam"] is False


def test_very_long_message_handling(message_analyzer):
    """Verify extremely long text (100,000+ characters) is safely handled without buffer overflow."""
    long_safe_text = "Standard monthly grocery bill payment transaction reference UPI 12345. " * 2000
    assert len(long_safe_text) > 100_000

    res = message_analyzer.analyze_message(long_safe_text)
    assert "scam_probability" in res
    assert 0.0 <= res["scam_probability"] <= 1.0


def test_very_long_message_with_scam_keyword(message_analyzer):
    """Verify long text with embedded scam keywords detects the lure cleanly."""
    filler = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 1000
    scam_text = filler + " Your electricity bill is pending and power disconnected tonight. Call 9876543210 " + filler
    res = message_analyzer.analyze_message(scam_text)
    assert res["scam_probability"] > 0.0
    assert "Electricity Bill Disconnection Scam" in res["detected_tactics"] or len(res["matched_keywords"]) > 0


# ==============================================================================
# 6. Missing Datasets & Invalid CSV Files
# ==============================================================================

def test_missing_dataset_file():
    """Verify loading non-existent dataset raises FileNotFoundError."""
    non_existent = Path("data/raw/completely_missing_dataset_12345.csv")
    with pytest.raises(FileNotFoundError):
        load_raw_transactions(non_existent)


def test_invalid_csv_schema():
    """Verify CSV missing required columns fails validation gracefully."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("wrong_col1,wrong_col2,wrong_col3\n1,2,3\n")
        temp_path = f.name

    try:
        df = pd.read_csv(temp_path)
        val_result = validate_dataset_schema(df)
        assert val_result["is_valid"] is False
        assert len(val_result["missing_columns"]) > 0
    finally:
        os.remove(temp_path)


# ==============================================================================
# 7. Missing Model Artifacts & Corrupted Model Files
# ==============================================================================

def test_missing_model_artifact_handling():
    """Verify UPIFraudDetector raises FileNotFoundError when model path does not exist."""
    missing_path = Path("artifacts/models/non_existent_model_file_9999.joblib")
    with pytest.raises(FileNotFoundError):
        UPIFraudDetector(model_path=missing_path)


def test_corrupted_model_file_handling():
    """Verify loading a corrupted model file fails with appropriate exception."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".joblib", delete=False) as f:
        f.write("THIS_IS_CORRUPT_NOT_A_VALID_JOBLIB_FILE_CONTENT")
        corrupt_path = Path(f.name)

    try:
        with pytest.raises(Exception):
            UPIFraudDetector(model_path=corrupt_path)
    finally:
        if corrupt_path.exists():
            os.remove(corrupt_path)


def test_message_analyzer_missing_model_graceful_fallback():
    """Verify MessageAnalyzer gracefully falls back to heuristic engine when model file is missing."""
    missing_model_path = Path("artifacts/models/non_existent_message_model.joblib")
    analyzer = MessageAnalyzer(model_path=missing_model_path, auto_load=True)
    assert analyzer.model_loaded is False
    # Should still classify via heuristics
    res = analyzer.analyze_message("Your power will be cut tonight at 9:30 PM due to pending electricity bill.")
    assert res["risk_tier"] in ("HIGH RISK", "SUSPICIOUS")
    assert res["scam_probability"] > 0.0


# ==============================================================================
# 8. Empty Transaction History & Empty Investigation Database
# ==============================================================================

def test_context_retriever_empty_history():
    """Verify ContextRetriever handles empty transaction history without crashing."""
    retriever = ContextRetriever()
    empty_history = []

    latest_high = retriever.get_latest_high_risk_transaction(empty_history)
    assert latest_high is None


def test_empty_case_database_queries():
    """Verify CaseDatabase query methods work gracefully on an empty database."""
    db = CaseDatabase(":memory:")

    assert db.list_cases() == []
    assert db.get_case("NON_EXISTENT_ID") is None
    assert db.get_case_by_transaction_id("NON_EXISTENT_TXN") is None

    counts = db.get_case_counts()
    assert counts["total"] == 0
    assert counts["open"] == 0
    assert counts["high_priority"] == 0


def test_fraud_intelligence_empty_transactions():
    """Verify FraudPatternDetector handles empty transaction or dataframe without error."""
    detector = FraudPatternDetector()
    results = detector.evaluate_single_transaction({})
    assert isinstance(results, list)
    assert len(results) == 0

    df_empty = detector.scan_dataset(pd.DataFrame())
    assert df_empty.empty


def test_monitoring_engine_empty_input():
    """Verify FraudMonitoringEngine handles empty transaction inputs gracefully."""
    monitoring = FraudMonitoringEngine()
    empty_summary = monitoring.get_monitoring_summary([], [])
    assert empty_summary["total_monitored"] == 0
    assert empty_summary["high_risk_count"] == 0


# ==============================================================================
# 9. Database Connection & Operation Failure Handling
# ==============================================================================

def test_database_duplicate_case_rejection():
    """Verify database prevents duplicate transactions from being registered twice."""
    db = CaseDatabase(":memory:")
    manager = FraudCaseManager(db)

    # First case should succeed
    cid1 = manager.create_case_from_transaction(
        transaction_id="TXN_DUP_001",
        amount=1000.0,
        transaction_type="P2P",
        receiver_name="Merchant A",
        receiver_upi_id="merchant.a@upi",
        fraud_probability=0.75,
        risk_category="HIGH RISK",
        risk_score=75.0
    )
    assert cid1 is not None

    # Duplicate case for same transaction_id must be rejected
    with pytest.raises(ValueError, match="already exists|Duplicate prevented"):
        manager.create_case_from_transaction(
            transaction_id="TXN_DUP_001",
            amount=1000.0,
            transaction_type="P2P",
            receiver_name="Merchant A",
            receiver_upi_id="merchant.a@upi",
            fraud_probability=0.75,
            risk_category="HIGH RISK",
            risk_score=75.0
        )


def test_update_non_existent_case():
    """Verify updating a non-existent case returns False rather than crashing."""
    db = CaseDatabase(":memory:")
    assert db.update_status("CASE-DOES-NOT-EXIST", "Resolved") is False
    assert db.update_priority("CASE-DOES-NOT-EXIST", "High") is False
    assert db.update_findings("CASE-DOES-NOT-EXIST", "Some findings") is False


def test_add_empty_note_rejected():
    """Verify adding an empty note raises ValueError."""
    db = CaseDatabase(":memory:")
    manager = FraudCaseManager(db)
    cid = manager.create_case_from_transaction(
        transaction_id="TXN_NOTE_001",
        amount=500.0,
        transaction_type="P2P",
        receiver_name="Merchant",
        receiver_upi_id="merchant@upi",
        fraud_probability=0.80,
        risk_category="HIGH RISK",
        risk_score=80.0
    )

    with pytest.raises(ValueError, match="Note text cannot be empty"):
        db.add_note(cid, "   ")
