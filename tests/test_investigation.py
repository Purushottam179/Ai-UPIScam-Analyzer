"""
Unit and Integration Tests for Automated Fraud Investigation and Case Management System.
Tests case creation, unique IDs, duplicate prevention, status & priority transitions,
investigator notes, database persistence, report generation (PDF, CSV, TXT),
and input validation against isolated temporary test databases.
"""

import pytest
from pathlib import Path
from datetime import datetime

from src.services.case_database import CaseDatabase, sanitize_payload
from src.services.case_manager import FraudCaseManager
from src.services.investigation_report import InvestigationReportGenerator


@pytest.fixture
def temp_db(tmp_path):
    """Provides a fresh isolated SQLite database file per test."""
    db_file = tmp_path / "test_cases.db"
    return CaseDatabase(db_file)


@pytest.fixture
def case_manager(temp_db):
    """Provides a FraudCaseManager instance backed by temp_db."""
    return FraudCaseManager(temp_db)


def test_case_creation_and_attributes(case_manager):
    """Verify that case creation automatically populates required forensic fields."""
    txn_data = {
        "transaction_id": "TXN_SIM_9001",
        "transaction_amount": 12500.0,
        "transaction_type": "COLLECT_REQUEST",
        "receiver_name": "State Electricity Billing Support",
        "receiver_upi_id": "elec.bill.support@paytm",
        "fraud_probability": 0.892,
        "risk_category": "HIGH RISK",
        "risk_score": 89.2,
        "detected_patterns": [
            "Suspicious Collect Request Channel Solicitation",
            "High-Value Transaction Anomaly (₹12,500.00 > ₹3,335.20)"
        ],
        "risk_explanations": ["High-risk collect request accompanied by urgency lure."]
    }

    case = case_manager.create_case(
        transaction_data=txn_data,
        investigator="Agent Fox",
        initial_notes="Triage initiated from live monitoring alert."
    )

    assert case["case_id"].startswith("CASE-")
    assert case["transaction_id"] == "TXN_SIM_9001"
    assert case["transaction_amount"] == 12500.0
    assert case["receiver_name"] == "State Electricity Billing Support"
    assert case["status"] == "Open"
    assert case["priority"] == "Critical"
    assert case["assigned_investigator"] == "Agent Fox"
    assert len(case["recommendations"]) >= 1
    assert len(case["detected_patterns"]) == 2

    # Verify initial note was logged
    notes = case_manager.get_case_notes(case["case_id"])
    assert len(notes) == 1
    assert notes[0]["author"] == "Agent Fox"
    assert "Triage initiated" in notes[0]["note_text"]


def test_unique_case_id_generation(case_manager):
    """Verify sequential, deterministic generation of unique Case IDs."""
    txn1 = {"transaction_id": "TXN_001", "transaction_amount": 500.0, "receiver_name": "A"}
    txn2 = {"transaction_id": "TXN_002", "transaction_amount": 600.0, "receiver_name": "B"}
    txn3 = {"transaction_id": "TXN_003", "transaction_amount": 700.0, "receiver_name": "C"}

    c1 = case_manager.create_case(txn1)
    c2 = case_manager.create_case(txn2)
    c3 = case_manager.create_case(txn3)

    assert c1["case_id"] != c2["case_id"]
    assert c2["case_id"] != c3["case_id"]
    assert c1["case_id"].endswith("-0001")
    assert c2["case_id"].endswith("-0002")
    assert c3["case_id"].endswith("-0003")


def test_duplicate_case_prevention(case_manager):
    """Verify duplicate case creation for the same transaction ID is strictly rejected."""
    txn = {"transaction_id": "TXN_DUPLICATE_TEST", "transaction_amount": 1000.0, "receiver_name": "Payee"}

    case_manager.create_case(txn)

    with pytest.raises(ValueError, match="already exists"):
        case_manager.create_case(txn)


def test_case_status_updates_and_timeline(case_manager):
    """Verify state transitions and audit timeline logging."""
    txn = {"transaction_id": "TXN_STATUS_TEST", "transaction_amount": 1200.0, "receiver_name": "Payee"}
    case = case_manager.create_case(txn)
    cid = case["case_id"]

    # Initial status
    assert case["status"] == "Open"
    assert case["resolution_timestamp"] is None

    # Transition to Under Investigation
    case_manager.update_case_status(cid, "Under Investigation", actor="Analyst 1", notes="Contacted customer")
    c_updated = case_manager.get_case(cid)
    assert c_updated["status"] == "Under Investigation"
    assert c_updated["resolution_timestamp"] is None

    # Transition to Resolved
    case_manager.update_case_status(cid, "Resolved", actor="Lead Analyst", notes="Customer confirmed benign test")
    c_resolved = case_manager.get_case(cid)
    assert c_resolved["status"] == "Resolved"
    assert c_resolved["resolution_timestamp"] is not None

    # Verify audit timeline
    timeline = case_manager.get_case_timeline(cid)
    assert len(timeline) >= 3
    action_types = [t["action_type"] for t in timeline]
    assert "CREATED" in action_types
    assert action_types.count("STATUS_CHANGE") == 2


def test_priority_updates(case_manager):
    """Verify priority escalation and logging."""
    txn = {"transaction_id": "TXN_PRIO_TEST", "transaction_amount": 800.0, "receiver_name": "Payee"}
    case = case_manager.create_case(txn, priority="Low")
    cid = case["case_id"]

    assert case["priority"] == "Low"

    case_manager.update_case_priority(cid, "Critical", actor="Supervisor")
    c_updated = case_manager.get_case(cid)
    assert c_updated["priority"] == "Critical"

    timeline = case_manager.get_case_timeline(cid)
    prio_events = [t for t in timeline if t["action_type"] == "PRIORITY_CHANGE"]
    assert len(prio_events) == 1
    assert "adjusted from 'Low' to 'Critical'" in prio_events[0]["description"]


def test_investigation_notes_and_findings(case_manager):
    """Verify multiple investigator notes and findings updates."""
    txn = {"transaction_id": "TXN_NOTES_TEST", "transaction_amount": 2500.0, "receiver_name": "Payee"}
    case = case_manager.create_case(txn)
    cid = case["case_id"]

    # Add notes
    case_manager.add_case_note(cid, "Note 1: Initial call unanswered.", author="Analyst A")
    case_manager.add_case_note(cid, "Note 2: User called back, confirmed no PIN was entered.", author="Analyst B")

    notes = case_manager.get_case_notes(cid)
    assert len(notes) == 2
    assert notes[0]["author"] == "Analyst A"
    assert notes[1]["author"] == "Analyst B"

    # Update findings
    case_manager.update_case_findings(cid, "Phishing attempt prevented by client-side advisory nudge.", actor="Analyst B")
    c_updated = case_manager.get_case(cid)
    assert "Phishing attempt prevented" in c_updated["findings"]


def test_database_persistence_across_instances(tmp_path):
    """Verify cases persist on disk across independent database manager lifecycles."""
    db_file = tmp_path / "persistent_storage.db"

    # Session 1: Create case and add note
    db1 = CaseDatabase(db_file)
    mgr1 = FraudCaseManager(db1)
    c1 = mgr1.create_case({
        "transaction_id": "TXN_PERSIST_001",
        "transaction_amount": 9999.0,
        "receiver_name": "Persistent Payee"
    })
    mgr1.add_case_note(c1["case_id"], "Persistent note test.")

    # Session 2: Instantiate completely fresh manager pointing to same SQLite file
    db2 = CaseDatabase(db_file)
    mgr2 = FraudCaseManager(db2)
    loaded_case = mgr2.get_case(c1["case_id"])

    assert loaded_case is not None
    assert loaded_case["case_id"] == c1["case_id"]
    assert loaded_case["transaction_amount"] == 9999.0
    assert loaded_case["receiver_name"] == "Persistent Payee"

    loaded_notes = mgr2.get_case_notes(c1["case_id"])
    assert len(loaded_notes) == 1
    assert loaded_notes[0]["note_text"] == "Persistent note test."


def test_case_report_generation(case_manager):
    """Verify report generator produces valid PDF, CSV, and TXT outputs."""
    txn = {
        "transaction_id": "TXN_REPORT_TEST",
        "transaction_amount": 4500.0,
        "transaction_type": "COLLECT_REQUEST",
        "receiver_name": "Refund Desk Support",
        "receiver_upi_id": "refund.support@paytm",
        "fraud_probability": 0.825,
        "risk_category": "HIGH RISK",
        "detected_patterns": ["Suspicious Collect Request Channel Solicitation"]
    }
    case = case_manager.create_case(txn)
    cid = case["case_id"]
    case_manager.add_case_note(cid, "Verified collect request lure pattern.")
    case_manager.update_case_findings(cid, "Concluded as social engineering collect trap.")

    notes = case_manager.get_case_notes(cid)
    timeline = case_manager.get_case_timeline(cid)

    # 1. PDF Report
    pdf_bytes = InvestigationReportGenerator.generate_pdf_report(case, notes, timeline)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")

    # 2. CSV Report
    csv_str = InvestigationReportGenerator.generate_csv_report(case, notes, timeline)
    assert isinstance(csv_str, str)
    assert "FRAUD INVESTIGATION CASE DOSSIER" in csv_str
    assert cid in csv_str
    assert "TXN_REPORT_TEST" in csv_str

    # 3. Text Report
    txt_str = InvestigationReportGenerator.generate_text_report(case, notes, timeline)
    assert isinstance(txt_str, str)
    assert cid in txt_str
    assert "INVESTIGATION RECOMMENDATIONS" in txt_str


def test_empty_case_history(case_manager):
    """Verify behavior when database contains no cases."""
    assert case_manager.list_cases() == []
    assert case_manager.get_case("NON_EXISTENT") is None

    counts = case_manager.get_case_counts()
    assert counts["total"] == 0
    assert counts["open"] == 0
    assert counts["under_investigation"] == 0
    assert counts["resolved"] == 0
    assert counts["closed"] == 0
    assert counts["high_priority"] == 0


def test_invalid_input_handling(case_manager):
    """Verify input validation errors for improper parameters."""
    # Missing transaction_id
    with pytest.raises(ValueError, match="valid 'transaction_id'"):
        case_manager.create_case({"transaction_amount": 500.0})

    # Zero or negative amount
    with pytest.raises(ValueError, match="strictly positive"):
        case_manager.create_case({"transaction_id": "TX_NEG", "transaction_amount": -100.0})

    # Invalid status
    c = case_manager.create_case({"transaction_id": "TX_ST", "transaction_amount": 100.0})
    with pytest.raises(ValueError, match="Invalid status"):
        case_manager.update_case_status(c["case_id"], "INVALID_STATUS")

    # Invalid priority
    with pytest.raises(ValueError, match="Invalid priority"):
        case_manager.update_case_priority(c["case_id"], "INVALID_PRIORITY")

    # Empty note text
    with pytest.raises(ValueError, match="cannot be empty"):
        case_manager.add_case_note(c["case_id"], "   ")


def test_sanitization_prohibits_credentials():
    """Verify sensitive credential keys are stripped from telemetry payloads."""
    raw = {
        "transaction_amount": 500.0,
        "upi_pin": "1234",
        "otp": "987654",
        "password": "secret_password",
        "nested": {
            "token": "bearer_xyz",
            "safe_key": "safe_val"
        }
    }

    sanitized = sanitize_payload(raw)

    assert "upi_pin" not in sanitized
    assert "otp" not in sanitized
    assert "password" not in sanitized
    assert "token" not in sanitized["nested"]
    assert sanitized["nested"]["safe_key"] == "safe_val"
    assert sanitized["transaction_amount"] == 500.0
