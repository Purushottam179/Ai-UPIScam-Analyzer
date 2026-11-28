"""
Voice Scam & Vishing Call Audio Forensic Service.

Analyzes phone call recordings and conversation transcripts for social engineering coercion,
police impersonation ('Digital Arrest'), utility cut-off threats, and screen-sharing lures.
"""

from typing import Dict, Any, List, Optional
import os
import re


class VoiceScamDetector:
    """Evaluates phone call audio transcripts and audio files for psychological coercion."""

    # Threat Signatures
    DIGITAL_ARREST_KEYWORDS = [
        "cbi", "police", "customs", "narcotics", "mha", "crime branch",
        "illegal parcel", "passport seized", "money laundering", "arrest warrant",
        "stay on skype", "stay on video call", "do not disconnect", "secret investigation"
    ]

    UTILITY_THREAT_KEYWORDS = [
        "electricity bill", "power disconnect", "cut off tonight", "power cut",
        "disconnection officer", "meter update", "pending bill 10 rupees"
    ]

    DEVICE_TAKEOVER_KEYWORDS = [
        "anydesk", "quicksupport", "teamviewer", "rustdesk", "screen share",
        "9 digit code", "download app from link", "grant permission"
    ]

    USSD_CALL_FORWARD_KEYWORDS = [
        "*401*", "*21*", "*62*", "*67*", "dial star", "forward calls"
    ]

    def analyze_call_transcript(self, transcript_text: str) -> Dict[str, Any]:
        """
        Evaluate transcribed call dialogue for psychological pressure & scam vectors.

        Args:
            transcript_text (str): Speech-to-text transcript or dialogue text.

        Returns:
            Dict[str, Any]: Coercion metrics, identified scam pattern, and risk classification.
        """
        text = str(transcript_text).strip()
        if not text:
            return {
                "is_valid": False,
                "risk_tier": "INVALID",
                "risk_score": 0.0,
                "summary": "No speech or transcript text provided.",
                "detected_threats": []
            }

        text_lower = text.lower()
        threats = []

        # 1. Digital Arrest / Law Enforcement Impersonation
        digital_arrest_matches = [k for k in self.DIGITAL_ARREST_KEYWORDS if k in text_lower]
        authority_score = min(100.0, len(digital_arrest_matches) * 28.0)
        if digital_arrest_matches:
            threats.append(f"Digital Arrest Coercion: Impersonates authority ({', '.join(digital_arrest_matches[:3])}).")

        # 2. Utility Cut-off Panic
        utility_matches = [k for k in self.UTILITY_THREAT_KEYWORDS if k in text_lower]
        if utility_matches:
            threats.append(f"Utility Cut-Off Panic: Threatens immediate power/utility disconnection.")

        # 3. Device Takeover / Remote Access
        takeover_matches = [k for k in self.DEVICE_TAKEOVER_KEYWORDS if k in text_lower]
        takeover_score = min(100.0, len(takeover_matches) * 35.0)
        if takeover_matches:
            threats.append(f"Remote Device Hijack Lure: Instructs victim to install remote control tool ({', '.join(takeover_matches[:2])}).")

        # 4. USSD Call Forwarding
        ussd_matches = [k for k in self.USSD_CALL_FORWARD_KEYWORDS if k in text_lower]
        if ussd_matches:
            threats.append("USSD Call Forwarding Manipulation: Coerces user to dial code diverting SMS & OTPs.")

        # 5. Urgency & Secrecy Pressure
        urgency_terms = ["immediately", "right now", "within 10 minutes", "urgent", "last chance", "before 9:30"]
        urgency_count = sum(1 for u in urgency_terms if u in text_lower)
        urgency_score = min(100.0, urgency_count * 25.0 + (30.0 if utility_matches else 0.0))

        isolation_terms = ["do not tell anyone", "confidential", "stay on line", "isolate yourself", "do not call relatives"]
        isolation_score = min(100.0, sum(1 for i in isolation_terms if i in text_lower) * 45.0)

        # Composite Risk Score Calculation
        composite_score = (
            (authority_score * 0.35) +
            (takeover_score * 0.30) +
            (urgency_score * 0.20) +
            (isolation_score * 0.15)
        )
        if ussd_matches or takeover_matches:
            composite_score = max(composite_score, 88.0)
        if digital_arrest_matches:
            composite_score = max(composite_score, 85.0)

        composite_score = min(99.0, max(2.0, composite_score))

        # Risk Tier Classification
        if composite_score >= 60.0:
            risk_tier = "CRITICAL VISHING ATTACK"
            header = "🚨 CRITICAL COERCIVE PHONE SCAM DETECTED"
            advisory = (
                "IMMEDIATELY HANG UP THE CALL! Police, CBI, and RBI never place citizens under 'Digital Arrest' via phone. "
                "Never install AnyDesk or dial USSD codes. Call cybercrime helpline 1930."
            )
        elif composite_score >= 25.0:
            risk_tier = "SUSPICIOUS CALL"
            header = "⚠️ ELEVATED SOCIAL ENGINEERING PRESSURE"
            advisory = "Verify independently through official bank helpline. Do not share any OTP or screen code."
        else:
            risk_tier = "SAFE / BENIGN"
            header = "✅ NO COERCIVE SCAM INDICATORS DETECTED"
            advisory = "Call exhibits standard non-coercive conversation characteristics."

        return {
            "is_valid": True,
            "transcript_snippet": text[:180] + ("..." if len(text) > 180 else ""),
            "risk_tier": risk_tier,
            "risk_score": round(composite_score, 1),
            "alert_header": header,
            "advisory": advisory,
            "detected_threats": threats,
            "metrics": {
                "authority_pressure": round(authority_score, 1),
                "urgency_index": round(urgency_score, 1),
                "takeover_risk": round(takeover_score, 1),
                "isolation_factor": round(isolation_score, 1)
            }
        }
