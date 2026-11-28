"""
Voice Scam & Vishing Call Audio Inspector Streamlit Page.

Evaluates phone call dialogue and recordings for psychological coercion,
law enforcement impersonation ('Digital Arrest'), and remote access traps.
"""

from typing import Dict, Any, Optional
import streamlit as st

from src.services.voice_scam_detector import VoiceScamDetector
from src.services.vernacular_service import VernacularWarningService
from src.ui.components import render_header

CALL_PRESETS = {
    "Select a realistic call scenario...": None,
    "🚔 CBI 'Digital Arrest' & Illegal Parcel Coercion (Critical Risk)": (
        "This is Officer Vikram Singh from the Mumbai Customs and Crime Branch. A parcel addressed to your Aadhaar number "
        "has been seized at the international airport containing 5 fake passports and narcotic drugs. A non-bailable arrest warrant "
        "has been issued against you under money laundering charges. You are placed under Digital Arrest right now. "
        "Do not disconnect this call, isolate yourself in a room, and do not inform any family member or we will send a police team."
    ),
    "⚡ Urgent Electricity Disconnection Threat (High Risk)": (
        "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM from the power sub-station "
        "because your previous month bill was not updated in the government server. Please call our disconnection officer "
        "immediately on 9876543210 and pay ₹10 update fee immediately via UPI or your meter will be blocked."
    ),
    "💻 Customer Care Screen Sharing & AnyDesk Lure (Critical Risk)": (
        "Hello sir, I am speaking from the central refund department of your bank. To credit your pending cashback of ₹4,200, "
        "we need to verify your UPI device. Please open Google Play Store and download AnyDesk QuickSupport app right now. "
        "Once installed, read out the 9-digit code on your screen so our server can verify your account."
    ),
    "🏦 Routine Bank Branch KYC Renewal Reminder (Safe)": (
        "Good morning Mr. Sharma, this is an automated courtesy reminder from State Bank regarding your savings account ending in 4102. "
        "Your periodic KYC update is due next month. Please visit your home branch with your original Aadhaar and PAN card at your convenience. "
        "Bank never asks for OTP or passwords."
    )
}


def render_voice_page() -> None:
    """Render the Voice Scam & Vishing Call Inspector page."""
    render_header(
        title="Voice Scam & Vishing Call Inspector",
        subtitle="Analyze telephone call dialogues for law enforcement impersonation ('Digital Arrest'), artificial panic, and remote-control traps.",
        icon="🎙️"
    )

    detector = VoiceScamDetector()

    # 1. Preset Selector Toolbar
    st.markdown("#### ⚡ Quick Call Dialogue Presets")
    selected_call_name = st.selectbox(
        "Load a realistic vishing call dialogue:",
        options=list(CALL_PRESETS.keys()),
        index=0,
        label_visibility="collapsed"
    )
    preset_text = CALL_PRESETS.get(selected_call_name)

    st.markdown("---")
    st.markdown("#### 📝 Call Transcript Dialogue")

    default_dialogue = preset_text or ""
    call_text = st.text_area(
        "Enter or paste telephone call dialogue:",
        value=default_dialogue,
        height=140,
        placeholder="Type or paste the words spoken by the caller..."
    )

    if st.button("🛡️ ANALYZE PHONE CALL FOR COERCION & SCAM VECTORS", key="btn_eval_call", use_container_width=True):
        if call_text.strip():
            result = detector.analyze_call_transcript(call_text)

            st.markdown("---")
            st.markdown("### 📋 Vishing Threat Assessment Results")

            tier = result["risk_tier"]
            tier_col = "#ef4444" if "CRITICAL" in tier else ("#f59e0b" if "SUSPICIOUS" in tier else "#10b981")

            st.markdown(
                f"""
                <div style="background-color: #131d33; border: 2px solid {tier_col}; border-radius: 8px; padding: 1.15rem; margin-bottom: 1.25rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
                        <div>
                            <div style="font-weight: 800; font-size: 1.2rem; color: {tier_col};">{result['alert_header']}</div>
                            <div style="color: #94a3b8; font-size: 0.88rem; margin-top: 0.2rem;">Coercion Score: <strong>{result['risk_score']}%</strong> &bull; Assessment: <strong>{tier}</strong></div>
                        </div>
                        <span style="background-color: {tier_col}; color: white; padding: 0.35rem 0.8rem; border-radius: 6px; font-weight: 800; font-size: 0.85rem;">
                            {tier}
                        </span>
                    </div>
                    <div style="margin-top: 0.75rem; font-size: 0.9rem; color: #f8fafc; line-height: 1.45;">
                        <strong>Emergency Guidance:</strong> {result['advisory']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Spoken warning alert
            st.markdown(VernacularWarningService.generate_speech_button_html("hi"), unsafe_allow_html=True)

            # Psychological Pressure Indices
            st.markdown("#### 🧠 Psychological Coercion Index Breakdown")
            metrics = result["metrics"]
            col_m1, col_m2, col_m3, col_m4 = st.columns(4)

            with col_m1:
                st.metric("Authority Impersonation", f"{metrics['authority_pressure']}%")
                st.progress(metrics['authority_pressure'] / 100.0)
            with col_m2:
                st.metric("Urgency & Panic Index", f"{metrics['urgency_index']}%")
                st.progress(metrics['urgency_index'] / 100.0)
            with col_m3:
                st.metric("Remote Hijack Risk", f"{metrics['takeover_risk']}%")
                st.progress(metrics['takeover_risk'] / 100.0)
            with col_m4:
                st.metric("Isolation & Secrecy", f"{metrics['isolation_factor']}%")
                st.progress(metrics['isolation_factor'] / 100.0)

            st.markdown("#### 🚨 Identified Threat Signatures")
            threats = result.get("detected_threats", [])
            if threats:
                for t in threats:
                    st.markdown(f"- ⛔ **{t}**")
            else:
                st.success("✅ No indicators of psychological coercion or fraudulent authority pressure detected.")
        else:
            st.warning("Please enter or select a call dialogue transcript to analyze.")
