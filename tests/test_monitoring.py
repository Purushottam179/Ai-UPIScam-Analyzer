"""
Unit and Integration Tests for Live Fraud Monitoring and Transaction Simulator.
Verifies fictional stream generation, reproducibility, ML inference integration,
alert triage, filtering, summary statistics, and edge cases.
"""

import pytest
from datetime import datetime

from src.services.transaction_simulator import (
    TransactionStreamSimulator,
    FICTIONAL_LEGITIMATE_PROFILES,
    FICTIONAL_SUSPICIOUS_PROFILES
)
from src.services.monitoring_engine import FraudMonitoringEngine
from src.services.fraud_detector import UPIFraudDetector


@pytest.fixture(scope="module")
def fraud_detector():
    """Shared fitted UPIFraudDetector instance."""
    return UPIFraudDetector()


@pytest.fixture(scope="module")
def monitoring_engine(fraud_detector):
    """Shared FraudMonitoringEngine instance."""
    return FraudMonitoringEngine(fraud_detector=fraud_detector)


def test_transaction_generation_structure():
    """Verify generated simulated transactions contain all required ML features and metadata."""
    sim = TransactionStreamSimulator(seed=42)
    txn = sim.generate_transaction(fraud_mode="auto")

    # ML input features
    required_ml_fields = [
        "transaction_amount",
        "transaction_type",
        "transaction_hour",
        "sender_transaction_count",
        "receiver_age_days",
        "is_new_receiver",
        "location_mismatch",
        "failed_attempts",
        "device_change",
        "suspicious_message"
    ]
    for field in required_ml_fields:
        assert field in txn, f"Missing ML input field: {field}"

    # Metadata fields
    for meta_field in ["transaction_id", "timestamp", "receiver_name", "receiver_upi_id", "payment_message"]:
        assert meta_field in txn, f"Missing metadata field: {meta_field}"

    # Value sanity constraints
    assert txn["transaction_amount"] > 0
    assert txn["transaction_type"] in {"P2P", "P2M", "COLLECT_REQUEST"}
    assert 0 <= txn["transaction_hour"] <= 23
    assert txn["is_new_receiver"] in (0, 1)
    assert txn["location_mismatch"] in (0, 1)
    assert txn["device_change"] in (0, 1)
    assert txn["suspicious_message"] in (0, 1)
    assert txn["transaction_id"].startswith("SIM-TXN-")


def test_reproducible_simulation():
    """Verify that using identical seeds produces perfectly deterministic transactions."""
    sim1 = TransactionStreamSimulator(seed=999)
    sim2 = TransactionStreamSimulator(seed=999)

    batch1 = sim1.generate_batch(batch_size=5)
    batch2 = sim2.generate_batch(batch_size=5)

    for t1, t2 in zip(batch1, batch2):
        assert t1["transaction_id"] == t2["transaction_id"]
        assert t1["transaction_amount"] == t2["transaction_amount"]
        assert t1["receiver_name"] == t2["receiver_name"]
        assert t1["receiver_upi_id"] == t2["receiver_upi_id"]
        assert t1["transaction_type"] == t2["transaction_type"]
        assert t1["is_new_receiver"] == t2["is_new_receiver"]


def test_simulation_modes_behavior():
    """Verify differences between 'fraud' and 'legitimate' generation modes."""
    sim = TransactionStreamSimulator(seed=101)

    # 1. Force Legitimate Mode
    legit_txns = [sim.generate_transaction(fraud_mode="legitimate") for _ in range(5)]
    for lt in legit_txns:
        assert lt["suspicious_message"] == 0
        assert lt["device_change"] == 0
        assert lt["location_mismatch"] == 0
        assert lt["transaction_amount"] <= 3500.0

    # 2. Force Fraud Mode
    fraud_txns = [sim.generate_transaction(fraud_mode="fraud") for _ in range(5)]
    for ft in fraud_txns:
        assert ft["is_new_receiver"] == 1
        assert ft["receiver_age_days"] <= 14


def test_fraud_engine_integration(monitoring_engine):
    """Verify simulated transaction inference through fitted ML model and risk service."""
    sim = TransactionStreamSimulator(seed=202)
    raw_txn = sim.generate_transaction(fraud_mode="auto")

    record, alert = monitoring_engine.process_transaction(raw_txn)

    assert "fraud_probability" in record
    assert 0.0 <= record["fraud_probability"] <= 1.0
    assert record["risk_category"] in {"SAFE", "LOW RISK", "SUSPICIOUS", "MEDIUM RISK", "HIGH RISK"}
    assert "detected_patterns" in record
    assert isinstance(record["detected_patterns"], list)
    assert "risk_explanations" in record
    assert len(record["risk_explanations"]) >= 1


def test_alert_generation_and_severity(monitoring_engine):
    """Verify security alerts are triggered for high risk transactions and omitted for safe."""
    sim = TransactionStreamSimulator(seed=303)

    # High fraud scenario
    fraud_txn = sim.generate_transaction(fraud_mode="fraud")
    rec_fraud, alert_fraud = monitoring_engine.process_transaction(fraud_txn)

    assert rec_fraud["risk_category"] in ("HIGH RISK", "SUSPICIOUS", "MEDIUM RISK")
    assert alert_fraud is not None
    assert alert_fraud["severity"] in {"CRITICAL", "HIGH", "MEDIUM"}
    assert alert_fraud["transaction_id"] == fraud_txn["transaction_id"]
    assert alert_fraud["reviewed"] is False
    assert "recommended_action" in alert_fraud

    # Clean legitimate scenario
    legit_txn = sim.generate_transaction(fraud_mode="legitimate")
    rec_legit, alert_legit = monitoring_engine.process_transaction(legit_txn)

    assert rec_legit["risk_category"] in ("SAFE", "LOW RISK")
    assert rec_legit["fraud_probability"] < 0.30
    assert alert_legit is None


def test_alert_filtering_and_review_lifecycle(monitoring_engine):
    """Verify alert filtering by severity and status, and the review update lifecycle."""
    sim = TransactionStreamSimulator(seed=404)
    history = []
    alerts = []

    # Ingest 10 transactions
    for _ in range(10):
        txn = sim.generate_transaction(fraud_mode="auto")
        monitoring_engine.process_and_ingest(txn, history, alerts)

    if not alerts:
        # Guarantee at least one alert for testing review
        f_txn = sim.generate_transaction(fraud_mode="fraud")
        monitoring_engine.process_and_ingest(f_txn, history, alerts)

    first_alert = alerts[0]
    target_id = first_alert["alert_id"]
    assert first_alert["reviewed"] is False

    # Mark as reviewed
    updated = monitoring_engine.mark_alert_reviewed(alerts, target_id, reviewed=True, notes="Verified benign probe")
    assert updated is True
    assert first_alert["reviewed"] is True
    assert first_alert["reviewed_at"] is not None
    assert first_alert["review_notes"] == "Verified benign probe"

    # Filter unreviewed vs reviewed
    reviewed_subset = monitoring_engine.filter_alerts(alerts, review_filter="REVIEWED")
    unreviewed_subset = monitoring_engine.filter_alerts(alerts, review_filter="UNREVIEWED")

    assert any(a["alert_id"] == target_id for a in reviewed_subset)
    assert not any(a["alert_id"] == target_id for a in unreviewed_subset)


def test_transaction_filtering(monitoring_engine):
    """Verify transaction list filtering by risk tier and search queries."""
    sim = TransactionStreamSimulator(seed=505)
    history = []
    alerts = []

    for _ in range(15):
        txn = sim.generate_transaction(fraud_mode="auto")
        monitoring_engine.process_and_ingest(txn, history, alerts)

    # Filter by risk tier
    safe_txns = monitoring_engine.filter_transactions(history, risk_filter="SAFE")
    for st in safe_txns:
        assert st["risk_category"] in ("SAFE", "LOW RISK")

    # Filter by query
    first = history[0]
    subquery = first["receiver_name"][:4]
    searched = monitoring_engine.filter_transactions(history, search_query=subquery)
    assert len(searched) >= 1
    assert any(subquery.lower() in t["receiver_name"].lower() for t in searched)


def test_empty_monitoring_history_and_summary(monitoring_engine):
    """Verify summary KPIs handle empty history cleanly without exceptions."""
    summary = monitoring_engine.get_monitoring_summary(
        history=[],
        alerts=[],
        status="PAUSED"
    )

    assert summary["status"] == "PAUSED"
    assert summary["total_monitored"] == 0
    assert summary["high_risk_count"] == 0
    assert summary["medium_risk_count"] == 0
    assert summary["low_risk_count"] == 0
    assert summary["total_alerts"] == 0
    assert summary["unreviewed_alerts"] == 0
    assert summary["avg_fraud_probability"] == 0.0
    assert summary["last_analysis_timestamp"] is None


def test_simulation_reset_behavior(monitoring_engine):
    """Verify simulation reset and buffer capping behavior."""
    sim = TransactionStreamSimulator(seed=606)
    history = []
    alerts = []

    # Ingest with small buffer limit of 5
    for _ in range(12):
        txn = sim.generate_transaction(fraud_mode="auto")
        monitoring_engine.process_and_ingest(txn, history, alerts, max_history=5, max_alerts=3)

    assert len(history) == 5
    assert len(alerts) <= 3

    # Reset simulator
    sim.reset(seed=606)
    assert sim.sequence_counter == 1000
    first_after_reset = sim.generate_transaction(fraud_mode="auto")
    assert first_after_reset["transaction_id"] == "SIM-TXN-01001"
