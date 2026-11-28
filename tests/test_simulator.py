"""
Unit and Integration Tests for UPI Payment Simulator Service.

Verifies:
1. Valid transaction input processing and sanitization.
2. Invalid transaction amounts and UPI ID format rejection.
3. Seamless integration with backend UPIFraudDetector.
4. Seamless integration with MessageAnalyzer for scam remarks.
5. Transaction cancellation record creation.
6. Simulated payment confirmation record creation.
7. Transaction history storage structure and field completeness.
"""

import pytest
from src.services.simulator import UPISimulatorService
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer


@pytest.fixture
def simulator_service():
    """Fixture providing initialized UPISimulatorService."""
    detector = UPIFraudDetector()
    message_analyzer = MessageAnalyzer()
    return UPISimulatorService(fraud_detector=detector, message_analyzer=message_analyzer)


def test_valid_transaction_input(simulator_service):
    """Verify that correctly formatted payment parameters pass validation."""
    raw = {
        "receiver_name": "Rohan Gupta",
        "receiver_upi_id": "rohan.gupta@okhdfcbank",
        "transaction_amount": 500.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "is_new_receiver": False,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Lunch share"
    }
    validated = simulator_service.validate_payment_inputs(raw)

    assert validated["receiver_name"] == "Rohan Gupta"
    assert validated["receiver_upi_id"] == "rohan.gupta@okhdfcbank"
    assert validated["transaction_amount"] == 500.0
    assert validated["transaction_type"] == "P2P"
    assert validated["is_new_receiver"] == 0


def test_invalid_transaction_amount_zero_or_negative(simulator_service):
    """Verify that zero and negative amounts raise ValueError."""
    for bad_amt in [0.0, -100.0, -0.01]:
        raw = {
            "receiver_name": "Test User",
            "receiver_upi_id": "test@paytm",
            "transaction_amount": bad_amt
        }
        with pytest.raises(ValueError, match="strictly greater than"):
            simulator_service.validate_payment_inputs(raw)


def test_invalid_upi_id_format(simulator_service):
    """Verify that invalid UPI IDs without handle delimiter are rejected."""
    for bad_upi in ["invalid_upi_id", "no_at_symbol.com", ""]:
        raw = {
            "receiver_name": "Test User",
            "receiver_upi_id": bad_upi,
            "transaction_amount": 100.0
        }
        with pytest.raises(ValueError, match="Invalid UPI ID format|required"):
            simulator_service.validate_payment_inputs(raw)


def test_fraud_engine_integration(simulator_service):
    """Verify that simulator calls existing fraud detector and returns risk assessment."""
    raw = {
        "receiver_name": "Sharma Tea Stall",
        "receiver_upi_id": "sharmacafe@paytm",
        "transaction_amount": 120.0,
        "transaction_type": "P2M",
        "transaction_hour": 11,
        "is_new_receiver": False,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Chai and toast"
    }
    assessment = simulator_service.analyze_simulation(raw)

    assert "simulation_id" in assessment
    assert assessment["risk_category"] == "LOW RISK"
    assert assessment["fraud_probability"] < 0.30
    assert assessment["receiver_name"] == "Sharma Tea Stall"
    assert "detector_raw_output" in assessment


def test_message_analyzer_integration_scam(simulator_service):
    """Verify that scam message in payment simulator triggers high-risk override."""
    raw = {
        "receiver_name": "Electricity Disconnection Cell",
        "receiver_upi_id": "urgent.power.bill@okaxis",
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 20,
        "is_new_receiver": True,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Your electricity bill is overdue. Power will be disconnected tonight. Pay immediately."
    }
    assessment = simulator_service.analyze_simulation(raw)

    assert assessment["risk_category"] == "HIGH RISK"
    assert assessment["fraud_probability"] >= 0.70
    assert assessment["domain_override"] is True
    assert any("electricity" in ind.lower() or "collect" in ind.lower() for ind in assessment["suspicious_indicators"])


def test_transaction_cancellation_record(simulator_service):
    """Verify cancellation builds proper history record with Cancelled status."""
    assessment = {
        "simulation_id": "SIM-UPI-TEST-100",
        "timestamp": "2026-11-16 15:30:00",
        "receiver_name": "Suspicious Entity",
        "receiver_upi_id": "scammer@ybl",
        "transaction_amount": 10000.0,
        "transaction_type": "COLLECT_REQUEST",
        "fraud_probability": 0.985,
        "risk_category": "HIGH RISK",
        "risk_score": 98.5,
        "domain_override": True,
        "suspicious_indicators": ["Collect request with lure keywords"],
        "recommended_action": "Do not proceed."
    }
    record = simulator_service.create_history_record(assessment, user_decision="Cancelled")

    assert record["user_decision"] == "Cancelled"
    assert record["reference_id"] == "SIM-UPI-TEST-100"
    assert record["amount"] == "₹10,000.00"
    assert record["risk_category"] == "HIGH RISK"


def test_simulated_payment_confirmation_record(simulator_service):
    """Verify confirmation builds proper history record with Simulated Payment status."""
    assessment = {
        "simulation_id": "SIM-UPI-TEST-200",
        "timestamp": "2026-11-16 15:31:00",
        "receiver_name": "Sharma Cafe",
        "receiver_upi_id": "cafe@paytm",
        "transaction_amount": 150.0,
        "transaction_type": "P2M",
        "fraud_probability": 0.001,
        "risk_category": "LOW RISK",
        "risk_score": 0.1,
        "domain_override": False,
        "suspicious_indicators": [],
        "recommended_action": "Proceed with payment."
    }
    record = simulator_service.create_history_record(assessment, user_decision="Simulated Payment")

    assert record["user_decision"] == "Simulated Payment"
    assert record["reference_id"] == "SIM-UPI-TEST-200"
    assert record["amount"] == "₹150.00"
    assert record["risk_category"] == "LOW RISK"


def test_transaction_history_storage_compatibility(simulator_service):
    """Verify that history record contains all necessary fields expected by UI history log."""
    raw = {
        "receiver_name": "Aman Verma",
        "receiver_upi_id": "aman@okhdfcbank",
        "transaction_amount": 250.0,
        "transaction_type": "P2P",
        "transaction_hour": 16,
        "is_new_receiver": False,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Snacks"
    }
    assessment = simulator_service.analyze_simulation(raw)
    record = simulator_service.create_history_record(assessment, user_decision="Simulated Payment")

    expected_keys = [
        "reference_id", "timestamp", "receiver_name", "receiver_upi_id",
        "amount", "transaction_type", "fraud_probability", "risk_category",
        "risk_score", "user_decision", "domain_override", "warning_indicators",
        "recommendation"
    ]
    for key in expected_keys:
        assert key in record, f"Expected key '{key}' missing from simulator history record"

