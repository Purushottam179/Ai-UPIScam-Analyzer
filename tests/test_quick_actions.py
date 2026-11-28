"""
Automated Streamlit AppTest for Quick Operational Actions and Navigation.
Verifies that all 6 Quick Action buttons, hero buttons, and sidebar buttons trigger seamless
navigation without raising StreamlitAPIException or runtime errors.
"""

import pytest
from streamlit.testing.v1 import AppTest


def test_quick_operational_action_risk_analyzer():
    """Verify clicking 'Launch Scan' navigates to Transaction Risk Analyzer without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception, f"Initial run threw exceptions: {at.exception}"

    btn = at.button(key="qa_btn_risk")
    assert btn is not None, "Button qa_btn_risk not found on Home Dashboard"
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_risk threw exception: {at.exception}"
    assert at.session_state["current_page"] == "⚡ Transaction Risk Analyzer"


def test_quick_operational_action_payment_sandbox():
    """Verify clicking 'Open Sandbox' navigates to UPI Payment Simulator without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="qa_btn_sim")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_sim threw exception: {at.exception}"
    assert at.session_state["current_page"] == "💳 UPI Payment Simulator"


def test_quick_operational_action_scam_message():
    """Verify clicking 'Scan Text' navigates to Scam Message Checker without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="qa_btn_msg")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_msg threw exception: {at.exception}"
    assert at.session_state["current_page"] == "💬 AI Scam Message Checker"


def test_quick_operational_action_qr_scanner():
    """Verify clicking 'Scan QR' navigates to UPI QR Code Scanner without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="qa_btn_qr")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_qr threw exception: {at.exception}"
    assert at.session_state["current_page"] == "📷 UPI QR Code Scanner"


def test_quick_operational_action_mule_network():
    """Verify clicking 'Mule Graph' navigates to Mule Ring Link Analysis without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="qa_btn_mule")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_mule threw exception: {at.exception}"
    assert at.session_state["current_page"] == "🕸️ Mule Ring Link Analysis"


def test_quick_operational_action_ai_assistant():
    """Verify clicking 'Ask Assistant' navigates to AI Fraud Assistant without error."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="qa_btn_ai")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking qa_btn_ai threw exception: {at.exception}"
    assert at.session_state["current_page"] == "🤖 AI Fraud Assistant"


def test_sidebar_quick_scan_button():
    """Verify clicking '⚡ Risk Scan' in sidebar navigates to Transaction Risk Analyzer."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="quick_nav_risk_btn")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking quick_nav_risk_btn threw exception: {at.exception}"
    assert at.session_state["current_page"] == "⚡ Transaction Risk Analyzer"


def test_sidebar_quick_sim_button():
    """Verify clicking '💳 Simulator' in sidebar navigates to UPI Payment Simulator."""
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception

    btn = at.button(key="quick_nav_sim_btn")
    assert btn is not None
    btn.click().run()

    assert not at.exception, f"Clicking quick_nav_sim_btn threw exception: {at.exception}"
    assert at.session_state["current_page"] == "💳 UPI Payment Simulator"
