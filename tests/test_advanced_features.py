"""
Unit and Integration Tests for Advanced Cybersecurity Capabilities:
1. UPI QR Code Fraud Scanner
2. Money Mule Ring & Graph Link Analysis
3. Voice Scam & Vishing Call Audio Inspector
4. Vernacular Multilingual Warnings & Speech Audio
5. Decoupled FastAPI Microservice Gateway
6. Automated 1930 Cybercrime Police Dossier Generator
"""

import pytest
from starlette.testclient import TestClient

from src.services.qr_scanner import UPIQRScanner
from src.services.mule_network import MuleNetworkAnalyzer
from src.services.voice_scam_detector import VoiceScamDetector
from src.services.vernacular_service import VernacularWarningService
from src.services.cybercrime_dossier import CybercrimeDossierGenerator
from src.api.main import app
from src.ui.sidebar import PAGE_OPTIONS


def test_qr_scanner_valid_merchant():
    """Verify QR scanner correctly approves standard benign merchant code."""
    scanner = UPIQRScanner()
    uri = "upi://pay?pa=starbucks@okaxis&pn=Starbucks&mc=5812&cu=INR"
    res = scanner.analyze_qr_code(uri)

    assert res["is_valid_qr"] is True
    assert res["risk_tier"] == "SAFE"
    assert res["fraud_probability"] < 0.25
    assert res["parsed_data"]["vpa"] == "starbucks@okaxis"


def test_qr_scanner_fraudulent_cashback_trap():
    """Verify QR scanner catches pre-set amounts disguised as cashbacks."""
    scanner = UPIQRScanner()
    uri = "upi://pay?pa=refund.desk.fast@paytm&pn=Amazon%20Refund&am=8500.00&tn=Receive%20Cashback&cu=INR"
    res = scanner.analyze_qr_code(uri)

    assert res["is_valid_qr"] is True
    assert res["risk_tier"] in ("CRITICAL RISK", "SUSPICIOUS")
    assert res["is_fraud"] is True or res["fraud_probability"] >= 0.50
    assert any("Cash-Out Trap" in p or "Mule" in p for p in res["detected_patterns"])


def test_qr_scanner_invalid_uri():
    """Verify graceful rejection of non-UPI URLs."""
    scanner = UPIQRScanner()
    res = scanner.analyze_qr_code("https://malicious-phishing-site.com/login")
    assert res["is_valid_qr"] is False
    assert res["risk_tier"] == "INVALID"


def test_mule_network_detection():
    """Verify graph network analyzer detects mule cascades and produces visualization."""
    analyzer = MuleNetworkAnalyzer()
    mules = analyzer.detect_mule_accounts()

    assert isinstance(mules, list)
    assert len(mules) > 0
    top_mule = mules[0]
    assert "vpa" in top_mule
    assert "role" in top_mule
    assert "risk_score" in top_mule
    assert top_mule["risk_score"] > 80.0

    # Verify Plotly graph generator
    fig = analyzer.generate_network_figure()
    assert fig is not None
    assert len(fig.data) >= 2


def test_voice_scam_detector_digital_arrest():
    """Verify vishing detector identifies law enforcement impersonation."""
    detector = VoiceScamDetector()
    call_text = (
        "This is CBI Officer Vikram. An illegal parcel with narcotics and passports "
        "has been seized under your Aadhaar. An arrest warrant is active. You are under Digital Arrest right now. "
        "Do not disconnect and stay on video call."
    )
    res = detector.analyze_call_transcript(call_text)

    assert res["is_valid"] is True
    assert res["risk_tier"] == "CRITICAL VISHING ATTACK"
    assert res["risk_score"] >= 70.0
    assert res["metrics"]["authority_pressure"] >= 50.0
    assert any("Digital Arrest" in t for t in res["detected_threats"])


def test_voice_scam_detector_remote_access_trap():
    """Verify vishing detector identifies remote screen sharing traps."""
    detector = VoiceScamDetector()
    call_text = "Please download AnyDesk QuickSupport app and read the 9 digit code on your screen to claim your refund."
    res = detector.analyze_call_transcript(call_text)

    assert res["is_valid"] is True
    assert res["risk_tier"] == "CRITICAL VISHING ATTACK"
    assert res["metrics"]["takeover_risk"] >= 70.0


def test_vernacular_warning_service():
    """Verify vernacular translations and speech synthesis HTML generator in all 6 languages."""
    langs = VernacularWarningService.get_supported_languages()
    assert len(langs) == 6
    assert "hi" in langs
    assert "ta" in langs

    for l_code in langs:
        content = VernacularWarningService.get_warning_content(l_code)
        assert "golden_rule_title" in content
        assert "golden_rule_body" in content
        assert "speech_text" in content

        btn_html = VernacularWarningService.generate_speech_button_html(l_code)
        assert "<button" in btn_html
        assert "speechSynthesis" in btn_html


def test_cybercrime_dossier_generator():
    """Verify 1930 / FIR evidence dossier formats standard Indian legal complaint."""
    case_sample = {
        "transaction_id": "UPI-TEST-1930-888",
        "transaction_amount": 25000.0,
        "receiver_upi_id": "fraudster.mule@paytm",
        "receiver_name": "Fake Electricity Support",
        "risk_category": "CRITICAL RISK",
        "risk_score": 98.5,
        "detected_patterns": ["Mule Account", "Urgent Threat"]
    }
    dossier = CybercrimeDossierGenerator.generate_dossier(case_sample, complainant_name="Ramesh Kumar")

    assert dossier["incident_id"] == "UPI-TEST-1930-888"
    assert dossier["disputed_amount"] == 25000.0
    assert "FORMAL COMPLAINT OF ONLINE FINANCIAL FRAUD" in dossier["complaint_markdown"]
    assert "Section 66D of Information Technology Act" in dossier["complaint_markdown"]
    assert "Section 318(4)" in dossier["complaint_markdown"]
    assert "Ramesh Kumar" in dossier["complaint_markdown"]
    assert len(dossier["statutory_sections"]) >= 3


def test_fastapi_gateway_endpoints():
    """Verify FastAPI REST API endpoints function as expected."""
    client = TestClient(app)

    # 1. Healthcheck
    h_res = client.get("/health")
    assert h_res.status_code == 200
    assert h_res.json()["status"] == "healthy"

    # 2. Risk Prediction
    p_res = client.post("/api/v1/predict", json={
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 3,
        "sender_transaction_count": 1,
        "receiver_age_days": 5,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 2,
        "device_change": 1,
        "suspicious_message": 1
    })
    assert p_res.status_code == 200
    p_data = p_res.json()
    assert "fraud_probability" in p_data
    assert "risk_category" in p_data
    assert p_data["fraud_probability"] > 0.50

    # 3. Message Scanner
    m_res = client.post("/api/v1/scan-message", json={
        "message_text": "Electricity bill unpaid. Power cut at 9:30 PM. Call 9876543210 immediately."
    })
    assert m_res.status_code == 200
    assert m_res.json()["is_scam"] is True

    # 4. QR Scanner
    q_res = client.post("/api/v1/scan-qr", json={
        "qr_payload": "upi://pay?pa=chaiwala@okaxis&pn=Tea%20Stall&mc=5812&cu=INR"
    })
    assert q_res.status_code == 200
    assert q_res.json()["risk_tier"] == "SAFE"

    # 5. Call Scanner
    c_res = client.post("/api/v1/scan-call", json={
        "transcript_text": "This is CBI customs officer. Narcotics found. You are under digital arrest."
    })
    assert c_res.status_code == 200
    assert c_res.json()["risk_tier"] == "CRITICAL VISHING ATTACK"

    # 6. FIR Generator
    f_res = client.post("/api/v1/generate-fir", json={
        "transaction_id": "REST-TXN-001",
        "amount": 5000.0,
        "receiver_upi_id": "mule@paytm",
        "receiver_name": "Scam Payee"
    })
    assert f_res.status_code == 200
    assert "FORMAL COMPLAINT" in f_res.json()["complaint_markdown"]


def test_sidebar_registers_all_new_modules():
    """Verify new capabilities are formally registered in sidebar PAGE_OPTIONS."""
    assert "📷 UPI QR Code Scanner" in PAGE_OPTIONS
    assert "🎙️ Vishing Call Inspector" in PAGE_OPTIONS
    assert "🕸️ Mule Ring Link Analysis" in PAGE_OPTIONS
