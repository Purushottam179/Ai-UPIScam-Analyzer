"""
FastAPI Enterprise REST Gateway for AI-Powered UPI Fraud Detection.

Exposes low-latency inference endpoints for behavioral risk prediction,
NLP scam message analysis, QR code inspection, and 1930 Cybercrime Dossier generation.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.services.qr_scanner import UPIQRScanner
from src.services.voice_scam_detector import VoiceScamDetector
from src.services.cybercrime_dossier import CybercrimeDossierGenerator

app = FastAPI(
    title="AI UPI Fraud Shield API",
    description="Enterprise REST API Gateway for pre-transaction cognitive fraud defense and threat intelligence.",
    version="2.5.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Lazy singleton loaders
_detector: Optional[UPIFraudDetector] = None
_message_analyzer: Optional[MessageAnalyzer] = None
_qr_scanner = UPIQRScanner()
_voice_detector = VoiceScamDetector()


def get_detector() -> UPIFraudDetector:
    global _detector
    if _detector is None:
        _detector = UPIFraudDetector()
    return _detector


def get_message_analyzer() -> MessageAnalyzer:
    global _message_analyzer
    if _message_analyzer is None:
        _message_analyzer = MessageAnalyzer()
    return _message_analyzer


# --- Request & Response Models ---
class TransactionRequest(BaseModel):
    transaction_amount: float = Field(..., gt=0, description="Amount intended to transfer in INR")
    transaction_type: str = Field(default="P2P", description="P2P, P2M, or COLLECT_REQUEST")
    transaction_hour: int = Field(default=14, ge=0, le=23, description="Hour of transaction (0-23)")
    sender_transaction_count: int = Field(default=3, ge=0, description="Sender 24-hour transaction velocity")
    receiver_age_days: int = Field(default=180, ge=0, description="Receiver VPA account age in days")
    is_new_receiver: int = Field(default=0, ge=0, le=1, description="1 if first-time transfer to payee, 0 otherwise")
    location_mismatch: int = Field(default=0, ge=0, le=1, description="1 if geo-IP mismatch detected, 0 otherwise")
    failed_attempts: int = Field(default=0, ge=0, description="Prior failed authentication attempts in session")
    device_change: int = Field(default=0, ge=0, le=1, description="1 if newly registered device, 0 otherwise")
    suspicious_message: int = Field(default=0, ge=0, le=1, description="1 if accompanied by coercive text, 0 otherwise")


class MessageRequest(BaseModel):
    message_text: str = Field(..., min_length=1, description="Text content of SMS, WhatsApp, or Telegram message")


class QRRequest(BaseModel):
    qr_payload: str = Field(..., min_length=1, description="Decoded UPI URI string (e.g. upi://pay?pa=...)")


class CallTranscriptRequest(BaseModel):
    transcript_text: str = Field(..., min_length=1, description="Transcribed dialogue of suspicious phone call")


class FIRRequest(BaseModel):
    transaction_id: str = Field(default="UPI-INCIDENT-001")
    amount: float = Field(default=15000.0)
    receiver_upi_id: str = Field(default="suspect.mule@paytm")
    receiver_name: str = Field(default="Fake Refund Desk")
    complainant_name: str = Field(default="Account Holder")
    complainant_phone: str = Field(default="+91-9876543210")
    risk_category: str = Field(default="HIGH RISK")


# --- Endpoints ---
@app.get("/", tags=["System"])
def root():
    return {
        "service": "AI UPI Fraud Shield API",
        "version": "2.5.0",
        "status": "ONLINE",
        "docs": "/docs",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health", tags=["System"])
def healthcheck():
    try:
        det = get_detector()
        msg_an = get_message_analyzer()
        return {
            "status": "healthy",
            "model_engine": "ONLINE",
            "nlp_scanner": "ONLINE" if msg_an.model_loaded else "OFFLINE",
            "decision_threshold": det.classification_threshold,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/predict", tags=["Fraud Detection"])
def predict_transaction_risk(req: TransactionRequest):
    try:
        det = get_detector()
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        result = det.predict_transaction(payload)
        return {
            "fraud_probability": result["prediction"]["fraud_probability"],
            "risk_category": result["risk_assessment"]["risk_category"],
            "risk_score": result["risk_assessment"]["risk_score"],
            "recommended_action": result["risk_assessment"]["recommended_action"],
            "domain_override": result["risk_assessment"]["domain_override_applied"],
            "top_shap_factors": result.get("shap_explanation", {}).get("top_risk_increasing_factors", [])[:3]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/scan-message", tags=["NLP Scam Detection"])
def scan_message(req: MessageRequest):
    try:
        msg_an = get_message_analyzer()
        res = msg_an.analyze_message(req.message_text)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/scan-qr", tags=["QR Code Defense"])
def scan_qr_code(req: QRRequest):
    try:
        return _qr_scanner.analyze_qr_code(req.qr_payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/scan-call", tags=["Voice Vishing Defense"])
def scan_voice_call(req: CallTranscriptRequest):
    try:
        return _voice_detector.analyze_call_transcript(req.transcript_text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/generate-fir", tags=["Investigation & Compliance"])
def generate_1930_dossier(req: FIRRequest):
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return CybercrimeDossierGenerator.generate_dossier(
            case_or_transaction=payload,
            complainant_name=req.complainant_name,
            complainant_phone=req.complainant_phone
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
