"""
Unit and Integration Tests for Fraud Intelligence and Pattern Detection Engine.

Verifies:
1. Repeated transaction / high velocity detection.
2. High-value transaction anomaly detection.
3. Young new receiver / mule account pattern detection.
4. Multiple failed payment attempts (authentication distress).
5. Dataset pattern aggregation and multi-factor scoring.
6. Graceful handling of empty or missing datasets.
7. End-to-end transaction investigation with model integration.
8. Comprehensive threat intelligence report generation and formatting.
"""

import pytest
import pandas as pd
from src.services.fraud_intelligence import (
    FraudPatternDetector,
    BehavioralAnalyzer,
    FraudInvestigationEngine,
    IntelligenceReportGenerator
)
from src.services.fraud_detector import UPIFraudDetector


@pytest.fixture
def detector():
    """Fixture providing initialized FraudPatternDetector."""
    return FraudPatternDetector(high_amount_threshold=3335.20, velocity_threshold=8, mule_account_max_days=14)


@pytest.fixture
def sample_dataset():
    """Fixture providing a small synthetic dataset for testing."""
    return pd.DataFrame([
        {
            "transaction_id": "TXN_TEST_001",
            "transaction_amount": 150.0,
            "transaction_type": "P2M",
            "transaction_hour": 14,
            "sender_transaction_count": 2,
            "receiver_age_days": 365,
            "is_new_receiver": 0,
            "location_mismatch": 0,
            "failed_attempts": 0,
            "device_change": 0,
            "suspicious_message": 0,
            "is_fraud": 0
        },
        {
            "transaction_id": "TXN_TEST_002",
            "transaction_amount": 15000.0,
            "transaction_type": "COLLECT_REQUEST",
            "transaction_hour": 2,
            "sender_transaction_count": 10,
            "receiver_age_days": 5,
            "is_new_receiver": 1,
            "location_mismatch": 1,
            "failed_attempts": 3,
            "device_change": 1,
            "suspicious_message": 1,
            "is_fraud": 1
        }
    ])


def test_repeated_transaction_detection(detector):
    """Verify detection of high velocity transaction bursts."""
    normal_txn = {"sender_transaction_count": 3}
    burst_txn = {"sender_transaction_count": 12}

    assert not any("Velocity" in p for p in detector.evaluate_single_transaction(normal_txn))
    assert any("Velocity" in p for p in detector.evaluate_single_transaction(burst_txn))


def test_high_value_transaction_detection(detector):
    """Verify detection of amounts exceeding empirical threshold."""
    low_amt = {"transaction_amount": 500.0}
    high_amt = {"transaction_amount": 12000.0}

    assert not any("High-Value" in p for p in detector.evaluate_single_transaction(low_amt))
    assert any("High-Value" in p for p in detector.evaluate_single_transaction(high_amt))


def test_new_receiver_detection(detector):
    """Verify detection of transfers to young unverified VPAs."""
    est_recv = {"is_new_receiver": 0, "receiver_age_days": 200}
    young_new = {"is_new_receiver": 1, "receiver_age_days": 4}

    assert not any("Young/Unverified" in p for p in detector.evaluate_single_transaction(est_recv))
    assert any("Young/Unverified" in p for p in detector.evaluate_single_transaction(young_new))


def test_failed_attempt_detection(detector):
    """Verify detection of multiple failed authentication attempts."""
    zero_fails = {"failed_attempts": 0}
    multi_fails = {"failed_attempts": 3}

    assert not any("Authentication Distress" in p for p in detector.evaluate_single_transaction(zero_fails))
    assert any("Authentication Distress" in p for p in detector.evaluate_single_transaction(multi_fails))


def test_pattern_aggregation(detector, sample_dataset):
    """Verify dataset scanning annotates columns and calculates total active patterns."""
    scanned = detector.scan_dataset(sample_dataset)

    assert "total_active_patterns" in scanned.columns
    assert "is_pattern_suspicious" in scanned.columns
    # Row 1 is normal -> 0 patterns
    assert scanned.loc[0, "total_active_patterns"] == 0
    assert not scanned.loc[0, "is_pattern_suspicious"]
    # Row 2 is multi-anomaly -> multiple patterns
    assert scanned.loc[1, "total_active_patterns"] >= 4
    assert bool(scanned.loc[1, "is_pattern_suspicious"]) is True


def test_empty_dataset_handling(detector):
    """Verify pattern detector, behavioral analyzer, and reports handle empty input safely."""
    empty_df = pd.DataFrame()

    scanned_empty = detector.scan_dataset(empty_df)
    assert scanned_empty.empty

    benchmarks_empty = BehavioralAnalyzer.compute_behavioral_benchmarks(empty_df)
    assert benchmarks_empty["total_records"] == 0

    report_empty = IntelligenceReportGenerator.generate_report_dict(empty_df, benchmarks_empty)
    assert report_empty["total_records_analyzed"] == 0


def test_fraud_investigation_engine(sample_dataset):
    """Verify investigation engine locates record, performs inference, and extracts XAI attributions."""
    upi_detector = UPIFraudDetector()
    engine = FraudInvestigationEngine(detector=upi_detector)

    case = engine.investigate_by_id("TXN_TEST_002", sample_dataset)

    assert case["transaction_id"] == "TXN_TEST_002"
    assert case["risk_category"] == "HIGH RISK"
    assert case["fraud_probability"] >= 0.70
    assert case["pattern_count"] >= 3
    assert len(case["factors_increasing_risk"]) > 0


def test_fraud_intelligence_report_generation(detector, sample_dataset):
    """Verify intelligence report generation and string formatting."""
    scanned = detector.scan_dataset(sample_dataset)
    benchmarks = BehavioralAnalyzer.compute_behavioral_benchmarks(sample_dataset)

    report_dict = IntelligenceReportGenerator.generate_report_dict(scanned, benchmarks)
    assert "total_records_analyzed" in report_dict
    assert report_dict["total_records_analyzed"] == 2
    assert "pattern_frequencies" in report_dict

    text_report = IntelligenceReportGenerator.format_report_as_text(report_dict)
    assert "UPI FRAUD INTELLIGENCE" in text_report
    assert "EXECUTIVE THREAT TELEMETRY" in text_report
    assert "RECOMMENDED INSTITUTIONAL" in text_report
